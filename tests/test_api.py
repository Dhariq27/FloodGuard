"""Comprehensive API tests for the FloodGuard FastAPI prototype."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import app

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_FEATURES = json.loads(
    (ROOT / "models" / "refined" / "feature_columns.json").read_text(encoding="utf-8")
)


@pytest.fixture()
def client():
    with TestClient(app) as tc:
        yield tc


def test_root_endpoint(client: TestClient) -> None:
    res = client.get("/")
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "FloodGuard API"
    assert body["model_loaded"] is True
    assert "POST /predict" in body["endpoints"]
    assert "prototype" in body["prototype_notice"].lower()


def test_health_ok(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["rainfall_config_loaded"] is True
    assert body["reference_layers_loaded"] is True
    assert body["model_name"] == "RandomForest"
    assert body["feature_set"] == "Refined_V2_LowConfound"
    assert body["feature_count"] == 7


def test_predict_valid_and_response_structure(client: TestClient) -> None:
    res = client.post(
        "/predict",
        json={"latitude": 13.0213, "longitude": 80.2231, "rainfall_24h_mm": 75.0},
    )
    assert res.status_code == 200
    body = res.json()

    # Top-level structure
    for key in (
        "location",
        "susceptibility",
        "rainfall",
        "overall_risk",
        "contributing_factors",
        "computed_features",
        "feature_source",
        "data_quality_notes",
        "limitations",
    ):
        assert key in body

    # ML susceptibility checks
    susc = body["susceptibility"]
    assert susc["predicted_class"] in ("Low", "High")
    assert 0.0 <= susc["relative_score_high"] <= 1.0
    assert susc["model_name"] == "RandomForest"
    assert susc["feature_count"] == 7
    assert susc["is_calibrated_probability"] is False
    assert "not a real-world probability" in susc["note"].lower()

    # Rainfall rule layer kept separate
    rain = body["rainfall"]
    assert rain["rainfall_severity"] == "High"
    assert rain["imd_sub_category"] == "Heavy Rain (64.5-115.5 mm)"
    assert rain["is_ml_prediction"] is False

    # Overall risk & exact feature keys
    assert body["overall_risk"]["overall_risk"] in ("Low", "Medium", "High")
    assert body["feature_source"] == "backend_derived_2005_reference_layers"
    assert list(body["computed_features"].keys()) == EXPECTED_FEATURES
    assert len(body["contributing_factors"]) >= 4
    assert len(body["limitations"]) >= 3


def test_predict_outside_2005_depth_radius_flags_note(client: TestClient) -> None:
    # Tambaram is inside Greater Chennai Metro but >5 km from 2005 GCC surveyed depth points
    res = client.post(
        "/predict",
        json={"latitude": 12.9249, "longitude": 80.1000, "rainfall_24h_mm": 12.0},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["computed_features"]["hotspot_2005_idw_depth_k3"] is None
    assert body["rainfall"]["rainfall_severity"] == "Low"
    assert any("5 km" in n for n in body["data_quality_notes"])


def test_predict_missing_input(client: TestClient) -> None:
    res = client.post("/predict", json={"latitude": 13.0213, "longitude": 80.2231})
    assert res.status_code == 422


@pytest.mark.parametrize(
    "lat,lon",
    [
        (95.0, 80.22),     # invalid latitude
        (-95.0, 80.22),    # invalid latitude
        (13.02, 185.0),    # invalid longitude
        (12.9716, 77.5946),  # valid WGS84, but Bengaluru (outside Chennai domain)
    ],
)
def test_predict_invalid_or_out_of_domain_coords(client: TestClient, lat: float, lon: float) -> None:
    res = client.post(
        "/predict",
        json={"latitude": lat, "longitude": lon, "rainfall_24h_mm": 30.0},
    )
    assert res.status_code == 422


def test_predict_negative_rainfall(client: TestClient) -> None:
    res = client.post(
        "/predict",
        json={"latitude": 13.0213, "longitude": 80.2231, "rainfall_24h_mm": -5.0},
    )
    assert res.status_code == 422


def test_predict_extreme_rainfall(client: TestClient) -> None:
    # Cyclone Michaung Meenambakkam 24h peak (639.0 mm)
    res = client.post(
        "/predict",
        json={"latitude": 13.0213, "longitude": 80.2231, "rainfall_24h_mm": 639.0},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["rainfall"]["rainfall_severity"] == "High"
    assert "Extremely Heavy" in body["rainfall"]["imd_sub_category"]
    assert body["rainfall"]["extreme_advisory"] is not None


def test_predict_manual_spatial_features_override(client: TestClient) -> None:
    res = client.post(
        "/predict",
        json={
            "latitude": 13.0213,
            "longitude": 80.2231,
            "rainfall_24h_mm": 40.0,
            "spatial_features": {
                "in_flood_2005": 1,
                "dist_to_flood_2005_m": 0.0,
                "nearest_flood_2005_poly_area_km2": 1.25,
                "flood_2005_area_1000m_pct": 18.5,
                "hotspot_2005_idw_depth_k3": 2.4,
            },
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["feature_source"] == "caller_supplied_override"
    assert body["rainfall"]["rainfall_severity"] == "Medium"


def test_predict_incomplete_override_rejected(client: TestClient) -> None:
    res = client.post(
        "/predict",
        json={
            "latitude": 13.0213,
            "longitude": 80.2231,
            "rainfall_24h_mm": 40.0,
            "spatial_features": {"in_flood_2005": 1},
        },
    )
    assert res.status_code == 422


def test_model_loading_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FLOODGUARD_MODEL_DIR", "/tmp/does_not_exist_floodguard_model_xyz")
    with TestClient(app) as tc:
        h = tc.get("/health")
        assert h.status_code == 503
        hb = h.json()
        assert hb["status"] == "degraded"
        assert hb["model_loaded"] is False
        assert hb["error"] is not None

        p = tc.post(
            "/predict",
            json={"latitude": 13.0213, "longitude": 80.2231, "rainfall_24h_mm": 20.0},
        )
        assert p.status_code == 503


def test_cors_header_allowed_origin(client: TestClient) -> None:
    res = client.options(
        "/predict",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_allows_vercel_and_blocks_unknown(client: TestClient) -> None:
    ok = client.options(
        "/predict",
        headers={
            "Origin": "https://floodguard-frontend.vercel.app",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert ok.status_code == 200
    assert ok.headers.get("access-control-allow-origin") == "https://floodguard-frontend.vercel.app"

    blocked = client.options(
        "/predict",
        headers={
            "Origin": "https://evil-site.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert blocked.status_code == 400
    assert blocked.headers.get("access-control-allow-origin") is None
