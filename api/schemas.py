"""Pydantic request and response schemas for the FloodGuard API."""

from __future__ import annotations

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class SpatialFeaturesOverride(BaseModel):
    """Optional override for the 5 non-coordinate Refined_V2 model features.

    Normal frontend clients should OMIT this object — the backend derives all
    spatial features automatically from (latitude, longitude) using saved 2005
    reference layers. Only the exact 5 non-coordinate features accepted by the
    deployed model are exposed here.
    """

    in_flood_2005: Literal[0, 1] = Field(
        ..., description="1 if point lies inside a 2005 IRS flood extent polygon, else 0."
    )
    dist_to_flood_2005_m: float = Field(
        ..., ge=0.0, description="Distance in meters to nearest 2005 flood extent polygon boundary."
    )
    nearest_flood_2005_poly_area_km2: float = Field(
        ..., ge=0.0, description="Area in km^2 of the nearest 2005 flood extent polygon."
    )
    flood_2005_area_1000m_pct: float = Field(
        ..., ge=0.0, le=100.0, description="Percentage of a 1 km radius circle flooded in 2005."
    )
    hotspot_2005_idw_depth_k3: Optional[float] = Field(
        None,
        ge=0.0,
        description="Inverse-distance-weighted depth of 3 nearest 2005 hotspots within 5 km (null if >5 km away).",
    )


class PredictRequest(BaseModel):
    """Input payload for POST /predict."""

    latitude: float = Field(
        ..., ge=-90.0, le=90.0, description="WGS84 latitude in decimal degrees (Greater Chennai Metro: 12.50 to 13.70)."
    )
    longitude: float = Field(
        ..., ge=-180.0, le=180.0, description="WGS84 longitude in decimal degrees (Greater Chennai Metro: 79.50 to 80.50)."
    )
    rainfall_24h_mm: float = Field(
        ..., ge=0.0, description="24-hour accumulated rainfall in millimeters (must be non-negative)."
    )
    spatial_features: Optional[SpatialFeaturesOverride] = Field(
        None,
        description="Optional manual override for the 5 non-coordinate model features. Leave omitted for automatic derivation.",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "latitude": 13.0213,
                    "longitude": 80.2231,
                    "rainfall_24h_mm": 75.0,
                }
            ]
        }
    }


class LocationOut(BaseModel):
    latitude: float
    longitude: float


class SusceptibilityOut(BaseModel):
    predicted_class: Literal["Low", "High"]
    relative_score_high: float = Field(
        ..., ge=0.0, le=1.0, description="Uncalibrated relative severity score (NOT a real-world flood probability)."
    )
    model_name: str
    feature_set: str
    feature_count: int
    is_calibrated_probability: bool = False
    note: str


class RainfallOut(BaseModel):
    rainfall_24h_mm: float
    rainfall_severity: Literal["Low", "Medium", "High"]
    imd_sub_category: str
    rule_basis: str
    extreme_advisory: Optional[str] = None
    is_ml_prediction: bool = False


class OverallRiskOut(BaseModel):
    overall_risk: Literal["Low", "Medium", "High"]
    method: str
    disclaimer: str


class PredictResponse(BaseModel):
    location: LocationOut
    susceptibility: SusceptibilityOut
    rainfall: RainfallOut
    overall_risk: OverallRiskOut
    contributing_factors: List[str]
    computed_features: Dict[str, Optional[float]]
    feature_source: str
    data_quality_notes: List[str]
    limitations: List[str]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    model_loaded: bool
    rainfall_config_loaded: bool
    reference_layers_loaded: bool
    model_name: Optional[str] = None
    feature_set: Optional[str] = None
    feature_count: Optional[int] = None
    error: Optional[str] = None


class RootResponse(BaseModel):
    name: str
    version: str
    stage: str
    description: str
    model_loaded: bool
    docs_url: str
    endpoints: Dict[str, str]
    prototype_notice: str
