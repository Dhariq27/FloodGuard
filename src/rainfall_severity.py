"""Stage 2: Rule-based & percentile-grounded Rainfall Severity Layer (non-ML).

Kept strictly SEPARATE from the ML location flood susceptibility model.
Calculates empirical rainfall statistics from:
  - gcc_rain_gauge_panel (urban automatic gauges, Aug 2021 - Dec 2023)
  - srg_rain (long-term Chennai/metro rain gauges, 1975 - 2026, 42 yrs)
  - POWER_Point_Daily (NASA MERRA-2 coarse 0.5x0.625 deg grid cell, Nov 2020 - Dec 2023)

IMPORTANT CAVEAT:
- These thresholds do NOT predict whether a specific street will flood.
- NASA POWER is a coarse satellite/reanalysis grid average and severely
  smooths out localized cloudburst peaks (max 141.1 mm vs 639.0 mm at gauge).
  It is reported for comparison ONLY — NOT used to set street-level thresholds.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "datasets" / "processed"

# Primary 24-hour rainfall severity thresholds (mm / 24h)
# Grounded in:
#   1) 42-year srg_rain rainy-day (>= 2.5 mm) empirical distribution:
#      p75 = 25.0 mm, p95 = 66.0 mm, p99 = 123.0 mm
#   2) Official IMD 24-hour rainfall classification:
#      Heavy >= 64.5 mm, Very Heavy >= 115.6 mm, Extremely Heavy >= 204.5 mm
THRESHOLD_MEDIUM_MM = 25.0   # >= srg_rain rainy-day p75 (25.0 mm)
THRESHOLD_HIGH_MM = 64.5     # == IMD Heavy Rainfall cutoff (~srg_rain rainy-day p95 = 66.0 mm)
THRESHOLD_VERY_HEAVY_MM = 115.6
THRESHOLD_EXTREME_MM = 204.5


def compute_source_summary(series: pd.Series, name: str, notes: str) -> Dict[str, Any]:
    """Compute transparent percentiles and IMD category counts for one dataset."""
    s = series.dropna().astype(float)
    wet = s[s > 0.0]
    rainy = s[s >= 2.5]  # IMD standard rainy-day definition

    def qdict(arr: pd.Series, qs: list[float]) -> Dict[str, float]:
        return {f"p{q * 100:g}": round(float(arr.quantile(q)), 2) for q in qs}

    return {
        "source": name,
        "notes": notes,
        "n_valid_obs": int(len(s)),
        "zero_rain_pct": round(100.0 * float((s == 0.0).mean()), 2),
        "n_wet_gt_0mm": int(len(wet)),
        "n_rainy_ge_2_5mm": int(len(rainy)),
        "max_mm": round(float(s.max()), 2),
        "percentiles_all_days_mm": qdict(s, [0.50, 0.75, 0.90, 0.95, 0.99, 0.999]),
        "percentiles_wet_days_mm": qdict(wet, [0.25, 0.50, 0.75, 0.90, 0.95, 0.99]),
        "percentiles_rainy_days_mm": qdict(rainy, [0.25, 0.50, 0.75, 0.90, 0.95, 0.99]),
        "imd_category_counts": {
            "dry_lt_2.5": int((s < 2.5).sum()),
            "light_2.5_to_15.5": int(((s >= 2.5) & (s < 15.6)).sum()),
            "moderate_15.6_to_64.4": int(((s >= 15.6) & (s < 64.5)).sum()),
            "heavy_64.5_to_115.5": int(((s >= 64.5) & (s < 115.6)).sum()),
            "very_heavy_115.6_to_204.4": int(((s >= 115.6) & (s < 204.5)).sum()),
            "extremely_heavy_ge_204.5": int((s >= 204.5).sum()),
        },
        "floodguard_3tier_counts_all_days": {
            "Low": int((s < THRESHOLD_MEDIUM_MM).sum()),
            "Medium": int(((s >= THRESHOLD_MEDIUM_MM) & (s < THRESHOLD_HIGH_MM)).sum()),
            "High": int((s >= THRESHOLD_HIGH_MM).sum()),
        },
        "floodguard_3tier_pct_rainy_days": {
            "Low": round(100.0 * float((rainy < THRESHOLD_MEDIUM_MM).mean()), 1),
            "Medium": round(100.0 * float(((rainy >= THRESHOLD_MEDIUM_MM) & (rainy < THRESHOLD_HIGH_MM)).mean()), 1),
            "High": round(100.0 * float((rainy >= THRESHOLD_HIGH_MM).mean()), 1),
        },
    }


def classify_rainfall_24h(rainfall_24h_mm: float) -> Dict[str, Any]:
    """Classify a 24-hour rainfall value (mm) into Low / Medium / High severity."""
    if rainfall_24h_mm < 0:
        raise ValueError("rainfall_24h_mm must be non-negative")

    if rainfall_24h_mm < 2.5:
        imd_label = "No Rain / Trace (<2.5 mm)"
    elif rainfall_24h_mm < 15.6:
        imd_label = "Light Rain (2.5-15.5 mm)"
    elif rainfall_24h_mm < THRESHOLD_HIGH_MM:
        imd_label = "Moderate Rain (15.6-64.4 mm)"
    elif rainfall_24h_mm < THRESHOLD_VERY_HEAVY_MM:
        imd_label = "Heavy Rain (64.5-115.5 mm)"
    elif rainfall_24h_mm < THRESHOLD_EXTREME_MM:
        imd_label = "Very Heavy Rain (115.6-204.4 mm)"
    else:
        imd_label = "Extremely Heavy Rain (>=204.5 mm)"

    if rainfall_24h_mm < THRESHOLD_MEDIUM_MM:
        severity = "Low"
        reason = f"{rainfall_24h_mm:.1f} mm/24h is below the 25.0 mm threshold (srg_rain rainy-day p75)."
    elif rainfall_24h_mm < THRESHOLD_HIGH_MM:
        severity = "Medium"
        reason = f"{rainfall_24h_mm:.1f} mm/24h is between 25.0 and 64.4 mm (srg_rain rainy-day p75 to IMD Heavy cutoff)."
    else:
        severity = "High"
        reason = f"{rainfall_24h_mm:.1f} mm/24h meets/exceeds 64.5 mm (IMD Heavy Rain; ~srg_rain rainy-day p95)."

    return {
        "rainfall_24h_mm": round(float(rainfall_24h_mm), 2),
        "rainfall_severity": severity,
        "imd_sub_category": imd_label,
        "rule_basis": reason,
        "is_ml_prediction": False,
    }


def combine_risk(susceptibility_class: str, rainfall_severity_class: str) -> Dict[str, Any]:
    """Transparent heuristic matrix combining ML location susceptibility + rainfall rules.

    NOT a calibrated real-world probability of flooding.
    """
    matrix = {
        ("Low", "Low"): "Low",
        ("Low", "Medium"): "Low",
        ("Low", "High"): "Medium",
        ("Medium", "Low"): "Low",
        ("Medium", "Medium"): "Medium",
        ("Medium", "High"): "High",
        ("High", "Low"): "Medium",
        ("High", "Medium"): "High",
        ("High", "High"): "High",
    }
    key = (susceptibility_class, rainfall_severity_class)
    if key not in matrix:
        raise ValueError(f"Unsupported combination: {key}")
    return {
        "overall_risk": matrix[key],
        "method": "transparent_rule_matrix",
        "disclaimer": (
            "Overall risk combines ML-predicted static location susceptibility "
            "with rule-based 24-hour rainfall severity. It is NOT a calibrated "
            "probability of flooding."
        ),
    }


def build_config() -> Dict[str, Any]:
    gcc = pd.read_parquet(PROCESSED_DIR / "rainfall_gcc_clean.parquet")
    srg = pd.read_parquet(PROCESSED_DIR / "rainfall_srg_clean.parquet")
    pwr = pd.read_parquet(PROCESSED_DIR / "rainfall_power_clean.parquet")

    srg_post2000 = srg.loc[srg["date"].dt.year >= 2000]

    config = {
        "layer_name": "FloodGuard Rainfall Severity Layer (Rule/Percentile-Based, Non-ML)",
        "units": "mm per 24 hours",
        "thresholds_mm_24h": {
            "Low": {"min": 0.0, "max_exclusive": THRESHOLD_MEDIUM_MM},
            "Medium": {"min": THRESHOLD_MEDIUM_MM, "max_exclusive": THRESHOLD_HIGH_MM},
            "High": {"min": THRESHOLD_HIGH_MM, "max_exclusive": None},
        },
        "high_sub_tiers_imd_mm_24h": {
            "Heavy": [THRESHOLD_HIGH_MM, 115.5],
            "Very Heavy": [THRESHOLD_VERY_HEAVY_MM, 204.4],
            "Extremely Heavy": [THRESHOLD_EXTREME_MM, None],
        },
        "risk_combination_matrix": {
            "Low_susceptibility": {"Low_rain": "Low", "Medium_rain": "Low", "High_rain": "Medium"},
            "Medium_susceptibility": {"Low_rain": "Low", "Medium_rain": "Medium", "High_rain": "High"},
            "High_susceptibility": {"Low_rain": "Medium", "Medium_rain": "High", "High_rain": "High"},
        },
        "source_comparisons": [
            compute_source_summary(
                srg["rainfall_24h_mm"],
                "srg_rain (all years, 1975-2026)",
                "Primary empirical baseline (42 yrs, missing 1977-1983, 1986, 2020, 2022; no lat/lon; renamed stations across eras).",
            ),
            compute_source_summary(
                srg_post2000["rainfall_24h_mm"],
                "srg_rain (post-2000)",
                "Stability check on modern decades; confirms p75=25.0 mm and p95=65.0 mm on rainy days.",
            ),
            compute_source_summary(
                gcc["rainfall_24h_mm"],
                "gcc_rain_gauge_panel (Aug 2021 - Dec 2023)",
                "Urban GCC automatic gauges (30 stations); 49.5% missing overall (100% null in 2020). Higher extremes incl. 639.0 mm (Cyclone Michaung, 2023-12-04).",
            ),
            compute_source_summary(
                pwr["rainfall_24h_mm"],
                "POWER_Point_Daily (MERRA-2, Nov 2020 - Dec 2023)",
                "Coarse 0.5 x 0.625 deg grid cell average; exhibits drizzle bias (only 19.7% zero-rain days) and peak smoothing (max 141.1 mm). NOT used for urban gauge thresholds.",
            ),
        ],
    }

    out_path = PROCESSED_DIR / "rainfall_severity_config.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(config, fh, indent=2)
    return config


if __name__ == "__main__":
    cfg = build_config()
    print("Rainfall severity config generated.")
    for src in cfg["source_comparisons"]:
        print(
            f"  - {src['source']}: rainy_p75={src['percentiles_rainy_days_mm']['p75']} mm, "
            f"rainy_p95={src['percentiles_rainy_days_mm']['p95']} mm, "
            f"max={src['max_mm']} mm"
        )
    print("Sample test -> 80.0 mm:", classify_rainfall_24h(80.0))
