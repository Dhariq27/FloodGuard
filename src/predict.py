"""Reusable inference module for FloodGuard ML (Stage 4 FastAPI backend).

Loads the refined RandomForest V2 model (7 low-confounding pre-event features)
from models/refined/ (configurable via FLOODGUARD_MODEL_DIR), reads the exact
feature order from feature_columns.json, and loads rainfall thresholds from
datasets/processed/rainfall_severity_config.json.

Strictly separates:
  1. ML location flood susceptibility (relative severity among reported hotspots;
     Low vs High — NOT calibrated real-world probability of flooding)
  2. Rule-based 24-hour rainfall severity (srg_rain p75 / IMD Heavy cutoff)
  3. Transparent heuristic overall risk matrix

Does NOT retrain or overwrite any saved model artifact.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
PROCESSED_DIR = ROOT / "datasets" / "processed"
DEFAULT_MODELS_DIR = ROOT / "models" / "refined"
RAINFALL_CONFIG_PATH = PROCESSED_DIR / "rainfall_severity_config.json"

# Training geographic domain (Greater Chennai Metro bounding box)
DOMAIN_LAT_MIN = 12.50
DOMAIN_LAT_MAX = 13.70
DOMAIN_LON_MIN = 79.50
DOMAIN_LON_MAX = 80.50

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import feature_engineering as fe


class OutOfDomainError(ValueError):
    """Raised when requested coordinates lie outside Greater Chennai Metro."""


class MissingFeatureError(ValueError):
    """Raised when caller supplies incomplete manual spatial features."""


class FloodGuardPredictor:
    """Loads saved refined ML pipeline, feature manifest, 2005 layers & rain rules."""

    def __init__(self, models_dir: Optional[Path] = None) -> None:
        env_dir = os.environ.get("FLOODGUARD_MODEL_DIR")
        self.models_dir = Path(models_dir or env_dir or DEFAULT_MODELS_DIR)

        model_path = self.models_dir / "best_model_pipeline.joblib"
        cols_path = self.models_dir / "feature_columns.json"
        meta_path = self.models_dir / "model_metadata.json"

        for p in (model_path, cols_path, meta_path):
            if not p.is_file():
                raise FileNotFoundError(f"Required model artifact not found: {p}")

        if not RAINFALL_CONFIG_PATH.is_file():
            raise FileNotFoundError(f"Rainfall severity config not found: {RAINFALL_CONFIG_PATH}")

        self.model = joblib.load(model_path)
        self.feature_columns: List[str] = json.loads(cols_path.read_text(encoding="utf-8"))
        self.metadata: Dict[str, Any] = json.loads(meta_path.read_text(encoding="utf-8"))
        self.rainfall_config: Dict[str, Any] = json.loads(RAINFALL_CONFIG_PATH.read_text(encoding="utf-8"))

        # Verify pipeline's expected feature count matches feature_columns.json
        expected_n = getattr(self.model, "n_features_in_", None)
        if expected_n is not None and int(expected_n) != len(self.feature_columns):
            raise ValueError(
                f"Feature mismatch: model expects {expected_n} features, "
                f"but feature_columns.json lists {len(self.feature_columns)}."
            )

        # Load strictly pre-event 2005 reference layers once at startup
        self.irs_pts = pd.read_parquet(PROCESSED_DIR / "hotspots_irs_2005_clean.parquet")
        self.polys_2005, self.areas_2005 = fe.load_metric_polygons(
            PROCESSED_DIR / "irs_flood_extent_2005_clean.parquet"
        )
        self.reference_layers_loaded = True

    def validate_domain(self, latitude: float, longitude: float) -> None:
        if not (DOMAIN_LAT_MIN <= latitude <= DOMAIN_LAT_MAX and DOMAIN_LON_MIN <= longitude <= DOMAIN_LON_MAX):
            raise OutOfDomainError(
                f"Coordinates ({latitude:.4f}, {longitude:.4f}) lie outside the Greater Chennai "
                f"Metro model domain (lat {DOMAIN_LAT_MIN}-{DOMAIN_LAT_MAX}, lon {DOMAIN_LON_MIN}-{DOMAIN_LON_MAX})."
            )

    def build_features_from_coords(self, latitude: float, longitude: float) -> tuple[pd.DataFrame, List[str]]:
        """Derive the exact 7 Refined_V2_LowConfound features from saved 2005 layers."""
        pts_x, pts_y = fe.to_meters_xy(np.array([longitude]), np.array([latitude]))
        core = pd.DataFrame({
            "latitude": [float(latitude)],
            "longitude": [float(longitude)],
        })
        f_ext = fe.compute_polygon_features(
            pts_x, pts_y, self.polys_2005, self.areas_2005, "flood_2005", [1000]
        )
        f_pts = fe.compute_hotspot_2005_features(pts_x, pts_y, self.irs_pts)

        combined = pd.concat([core, f_ext, f_pts], axis=1)
        missing_cols = [c for c in self.feature_columns if c not in combined.columns]
        if missing_cols:
            raise MissingFeatureError(f"Could not generate required spatial features: {missing_cols}")

        notes: List[str] = []
        if pd.isna(combined["hotspot_2005_idw_depth_k3"].iloc[0]):
            notes.append(
                "Location is >5 km from any 2005 surveyed Chennai depth point; "
                "hotspot_2005_idw_depth_k3 cannot be computed directly and is handled by "
                "the pipeline's training-fold median imputer (not fabricated)."
            )
        return combined[self.feature_columns], notes

    def classify_rainfall(self, rainfall_24h_mm: float) -> Dict[str, Any]:
        """Classify 24h rainfall using loaded rainfall_severity_config.json."""
        if rainfall_24h_mm < 0:
            raise ValueError("rainfall_24h_mm must be non-negative.")

        thresholds = self.rainfall_config["thresholds_mm_24h"]
        med_min = float(thresholds["Medium"]["min"])
        high_min = float(thresholds["High"]["min"])
        very_heavy_min = float(self.rainfall_config["high_sub_tiers_imd_mm_24h"]["Very Heavy"][0])
        extreme_min = float(self.rainfall_config["high_sub_tiers_imd_mm_24h"]["Extremely Heavy"][0])

        if rainfall_24h_mm < 2.5:
            imd_sub = "No Rain / Trace (<2.5 mm)"
        elif rainfall_24h_mm < 15.6:
            imd_sub = "Light Rain (2.5-15.5 mm)"
        elif rainfall_24h_mm < high_min:
            imd_sub = "Moderate Rain (15.6-64.4 mm)"
        elif rainfall_24h_mm < very_heavy_min:
            imd_sub = "Heavy Rain (64.5-115.5 mm)"
        elif rainfall_24h_mm < extreme_min:
            imd_sub = "Very Heavy Rain (115.6-204.4 mm)"
        else:
            imd_sub = "Extremely Heavy Rain (>=204.5 mm)"

        if rainfall_24h_mm < med_min:
            severity = "Low"
            basis = f"{rainfall_24h_mm:.1f} mm/24h is below {med_min:.1f} mm (42-year srg_rain rainy-day p75)."
        elif rainfall_24h_mm < high_min:
            severity = "Medium"
            basis = f"{rainfall_24h_mm:.1f} mm/24h is between {med_min:.1f} and {high_min - 0.1:.1f} mm (p75 to IMD Heavy cutoff)."
        else:
            severity = "High"
            basis = f"{rainfall_24h_mm:.1f} mm/24h meets/exceeds {high_min:.1f} mm (IMD Heavy Rain; ~srg_rain rainy-day p95)."

        advisory = None
        if rainfall_24h_mm >= extreme_min:
            advisory = "Extreme rainfall event (>=204.5 mm/24h): severe urban waterlogging possible regardless of historical hotspot tier."

        return {
            "rainfall_24h_mm": round(float(rainfall_24h_mm), 2),
            "rainfall_severity": severity,
            "imd_sub_category": imd_sub,
            "rule_basis": basis,
            "extreme_advisory": advisory,
            "is_ml_prediction": False,
        }

    def combine_overall_risk(self, susceptibility_class: str, rainfall_severity_class: str) -> Dict[str, Any]:
        """Combine ML susceptibility & rainfall severity using loaded config matrix."""
        matrix = self.rainfall_config["risk_combination_matrix"]
        row_key = f"{susceptibility_class}_susceptibility"
        col_key = f"{rainfall_severity_class}_rain"
        if row_key not in matrix or col_key not in matrix[row_key]:
            raise ValueError(f"Unsupported risk combination: ({susceptibility_class}, {rainfall_severity_class})")
        return {
            "overall_risk": matrix[row_key][col_key],
            "method": "transparent_rule_matrix",
            "disclaimer": (
                "Overall risk combines ML-predicted static location susceptibility "
                "with rule-based 24-hour rainfall severity. It is NOT a calibrated "
                "real-world probability of flooding."
            ),
        }

    def _explain_factors(self, feat_row: pd.Series, rain_info: Dict[str, Any]) -> List[str]:
        factors: List[str] = []
        d2005 = float(feat_row["dist_to_flood_2005_m"])
        if feat_row["in_flood_2005"] == 1:
            factors.append("Location falls inside the historical 2005 mapped flood extent.")
        elif d2005 <= 500:
            factors.append(f"Near historical 2005 flood extent boundary ({d2005:.0f} m away).")
        else:
            factors.append(f"Distance to nearest 2005 mapped flood extent: {d2005:.0f} m.")

        a1k = float(feat_row["flood_2005_area_1000m_pct"])
        factors.append(f"{a1k:.1f}% of the area within a 1 km radius was mapped as flooded in 2005.")

        poly_area = float(feat_row["nearest_flood_2005_poly_area_km2"])
        factors.append(f"Nearest 2005 flood polygon covers {poly_area:.3f} km².")

        depth = feat_row["hotspot_2005_idw_depth_k3"]
        if pd.notna(depth):
            factors.append(f"Nearby 2005 surveyed flood depth (IDW k=3 within 5 km): {float(depth):.2f} units.")
        else:
            factors.append("No 2005 surveyed depth point within 5 km (pipeline median imputer applied).")

        factors.append(f"Rainfall rule: {rain_info['rule_basis']}")
        if rain_info["extreme_advisory"]:
            factors.append(rain_info["extreme_advisory"])
        return factors

    def predict(
        self,
        latitude: float,
        longitude: float,
        rainfall_24h_mm: float,
        spatial_features_override: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        self.validate_domain(latitude, longitude)

        data_quality_notes: List[str] = []
        if spatial_features_override is not None:
            # Verify all required model features (except lat/lon which come from top-level) are supplied
            provided = {"latitude": float(latitude), "longitude": float(longitude), **spatial_features_override}
            missing = [c for c in self.feature_columns if c not in provided]
            if missing:
                raise MissingFeatureError(
                    f"Manual spatial_features override is missing required fields: {missing}"
                )
            X = pd.DataFrame([{c: (np.nan if provided[c] is None else float(provided[c])) for c in self.feature_columns}])
            if provided.get("hotspot_2005_idw_depth_k3") is None:
                data_quality_notes.append(
                    "hotspot_2005_idw_depth_k3 provided as null; handled by training-fold median imputer."
                )
            feature_source = "caller_supplied_override"
        else:
            X, data_quality_notes = self.build_features_from_coords(latitude, longitude)
            feature_source = "backend_derived_2005_reference_layers"

        pred_idx = int(self.model.predict(X)[0])
        proba = self.model.predict_proba(X)[0]
        susceptibility = "High" if pred_idx == 1 else "Low"
        score_high = round(float(proba[1]), 4)

        rain_info = self.classify_rainfall(rainfall_24h_mm)
        overall = self.combine_overall_risk(susceptibility, rain_info["rainfall_severity"])
        factors = self._explain_factors(X.iloc[0], rain_info)

        return {
            "location": {"latitude": float(latitude), "longitude": float(longitude)},
            "susceptibility": {
                "predicted_class": susceptibility,
                "relative_score_high": score_high,
                "model_name": self.metadata["selected_model_name"],
                "feature_set": self.metadata["selected_feature_set"],
                "feature_count": len(self.feature_columns),
                "is_calibrated_probability": False,
                "note": (
                    "Uncalibrated relative severity score (Low vs High) among reported Chennai "
                    "flood hotspots — NOT a real-world probability of flooding."
                ),
            },
            "rainfall": rain_info,
            "overall_risk": overall,
            "contributing_factors": factors,
            "computed_features": {
                k: (None if pd.isna(v) else round(float(v), 4))
                for k, v in X.iloc[0].to_dict().items()
            },
            "feature_source": feature_source,
            "data_quality_notes": data_quality_notes,
            "limitations": [
                self.metadata["scope_warning"],
                "Modest spatial validation performance (~61% accuracy, 0.658 High recall, 0.600 PR-AUC on primary 530 rows; ~66% accuracy, 0.687 ROC-AUC on GCC-only 326 rows); Fold 5 showed lower precision (0.355).",
                "Missing physical features: DEM elevation, slope, drainage network capacity, waterways, land use, and continuous hourly rainfall.",
                "Prototype system for relative susceptibility and rainfall severity assessment — NOT a validated real-time flood forecasting or emergency warning system.",
            ],
        }


if __name__ == "__main__":
    predictor = FloodGuardPredictor()
    sample = predictor.predict(latitude=13.0213, longitude=80.2231, rainfall_24h_mm=75.0)
    print(json.dumps(sample, indent=2))
