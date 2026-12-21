"""FastAPI backend for FloodGuard (Hybrid Option 1 — Prototype).

Serves:
  - GET  /         : Basic API info & prototype disclaimer
  - GET  /health   : API & model readiness check (HTTP 503 if model unavailable)
  - POST /predict  : Static ML flood susceptibility + rule-based 24h rainfall severity

Run locally:
  uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from api.schemas import (
    HealthResponse,
    PredictRequest,
    PredictResponse,
    RootResponse,
)
from predict import FloodGuardPredictor, MissingFeatureError, OutOfDomainError


def _parse_cors_origins() -> List[str]:
    raw = os.environ.get(
        "FLOODGUARD_CORS_ORIGINS",
        "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173",
    )
    return [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]


def _get_cors_origin_regex() -> Optional[str]:
    # Allow deployed Vercel production & preview origins by default.
    # Override with an explicit regex or empty string via FLOODGUARD_CORS_ORIGIN_REGEX.
    val = os.environ.get(
        "FLOODGUARD_CORS_ORIGIN_REGEX",
        r"^https://[a-zA-Z0-9-]+\.vercel\.app$",
    ).strip()
    return val or None


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.predictor = None
    app.state.model_load_error = None
    try:
        app.state.predictor = FloodGuardPredictor()
    except Exception as exc:
        app.state.model_load_error = str(exc)
    yield


app = FastAPI(
    title="FloodGuard API (Prototype)",
    version="1.0.0",
    description=(
        "Hybrid urban flood susceptibility & rainfall severity prototype for Greater Chennai. "
        "Combines a refined RandomForest model (7 pre-event spatial features, relative Low vs High "
        "severity among known hotspots) with a separate rule/percentile-based 24-hour rainfall layer. "
        "NOT a calibrated or validated real-time flood forecasting system."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_cors_origins(),
    allow_origin_regex=_get_cors_origin_regex(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


def _get_predictor(request: Request) -> Optional[FloodGuardPredictor]:
    return getattr(request.app.state, "predictor", None)


@app.get("/", response_model=RootResponse, tags=["Info"])
def read_root(request: Request) -> RootResponse:
    predictor = _get_predictor(request)
    return RootResponse(
        name="FloodGuard API",
        version=app.version,
        stage="Prototype (Hybrid Option 1 — Refined RandomForest V2 + Rainfall Rules)",
        description=(
            "Returns static location flood susceptibility (Low/High, uncalibrated relative score) "
            "and separate rule-based 24h rainfall severity (Low/Medium/High) for Greater Chennai."
        ),
        model_loaded=predictor is not None,
        docs_url="/docs",
        endpoints={
            "GET /": "Basic API information",
            "GET /health": "Model & API readiness status",
            "POST /predict": "Predict susceptibility, rainfall severity, and combined risk",
        },
        prototype_notice=(
            "Prototype only — NOT a validated real-time flood forecasting or emergency alert system."
        ),
    )


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check(request: Request):
    predictor = _get_predictor(request)
    if predictor is None:
        err = getattr(request.app.state, "model_load_error", "Model not loaded.")
        payload = HealthResponse(
            status="degraded",
            model_loaded=False,
            rainfall_config_loaded=False,
            reference_layers_loaded=False,
            error=err,
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(),
        )

    return HealthResponse(
        status="ok",
        model_loaded=True,
        rainfall_config_loaded=bool(predictor.rainfall_config),
        reference_layers_loaded=bool(predictor.reference_layers_loaded),
        model_name=predictor.metadata.get("selected_model_name"),
        feature_set=predictor.metadata.get("selected_feature_set"),
        feature_count=len(predictor.feature_columns),
    )


@app.post("/predict", response_model=PredictResponse, tags=["Prediction"])
def predict_risk(payload: PredictRequest, request: Request) -> PredictResponse:
    predictor = _get_predictor(request)
    if predictor is None:
        err = getattr(request.app.state, "model_load_error", "Model unavailable.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"FloodGuard ML model is not loaded: {err}",
        )

    override = payload.spatial_features.model_dump() if payload.spatial_features is not None else None
    try:
        result = predictor.predict(
            latitude=payload.latitude,
            longitude=payload.longitude,
            rainfall_24h_mm=payload.rainfall_24h_mm,
            spatial_features_override=override,
        )
    except (OutOfDomainError, MissingFeatureError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        )
    return PredictResponse(**result)
