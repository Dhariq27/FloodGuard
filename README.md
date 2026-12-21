# FloodGuard — Urban Flood Susceptibility & Rainfall Severity Prototype (Chennai)

> **Prototype Notice:** FloodGuard is an educational, scientifically validated **prototype** for **relative historical flood susceptibility (`Low` vs `High` among reported Chennai hotspots)** combined with a **separate rule/percentile-based 24-hour rainfall severity layer**. It is **NOT** a calibrated or validated real-time flood forecasting or emergency alert system.

---

## 1. Architecture Overview (Hybrid Option 1)

FloodGuard deliberately keeps **two components strictly separate**:

1. **ML Location Flood Susceptibility (`RandomForest`, `Refined_V2_LowConfound`, 7 features):**
   - Trained on **530 clean, non-conflicting 2015 Greater Chennai Metro hotspot rows** (`270 Low`, `260 High`).
   - Uses **only strictly pre-event 2005 spatial layers + coordinates** (zero 2015 same-event extent leakage, zero NEM 2020 future leakage, zero municipality-encoding columns).
   - Output is an **uncalibrated relative severity score**, NOT a real-world probability of flooding.
2. **Rule-Based 24-Hour Rainfall Severity Layer (`non-ML`):**
   - Thresholds grounded in **42-year `srg_rain` rainy-day percentiles** and **official IMD 24-hour categories**:
     - **Low:** `< 25.0 mm / 24h` (below `srg_rain` rainy-day p75)
     - **Medium:** `25.0 – 64.4 mm / 24h` (between p75 and IMD Heavy cutoff)
     - **High:** `≥ 64.5 mm / 24h` (IMD Heavy Rain ≈ `srg_rain` rainy-day p95; sub-tiers: Heavy, Very Heavy `≥ 115.6`, Extremely Heavy `≥ 204.5`)
3. **Combined Overall Risk Matrix:** Transparent rule matrix combining susceptibility + rainfall severity.

---

## 2. Project Structure

```text
Flood_Guard_Model/
├── datasets/
│   ├── raw/                  # 15 original uploaded CSV / Parquet files
│   └── processed/            # Harmonized 2015 features, 2005 ref layers, cleaned rainfall, configs
├── src/
│   ├── preprocessing.py      # Stage 2: Cleaning, harmonization, geometry repair, audit JSON
│   ├── feature_engineering.py# Stage 2: WGS84 local metric projection & STRtree spatial features
│   ├── rainfall_severity.py  # Stage 2: Standalone rule/percentile rainfall layer
│   ├── train.py              # Stage 3 (original): 5x3 nested spatial CV & ablation
│   ├── evaluate.py           # Stage 3 (original): Plots & classification reports
│   ├── train_refined.py      # Stage 3 Refinement: Deduplicated & low-confounding retraining
│   ├── evaluate_refined.py   # Stage 3 Refinement: Before/after charts & fold stability
│   └── predict.py            # Shared inference engine loaded by FastAPI
├── models/
│   ├── ...                   # Original Stage 3 LogisticRegression model (preserved untouched)
│   └── refined/              # DEPLOYED: RandomForest V2 (7 features) + metadata + feature order
├── api/
│   ├── main.py               # FastAPI app (GET /, GET /health, POST /predict, CORS)
│   ├── schemas.py            # Pydantic request/response schemas
│   └── samples/              # Real example JSON requests & responses
├── tests/
│   └── test_api.py           # 15 automated pytest checks
├── reports/
│   ├── dataset_feasibility_report.md
│   ├── stage2_data_report.md
│   ├── stage3_model_report.md
│   └── refined/stage3_refinement_report.md
├── .env.example              # CORS & model path configuration
├── requirements.txt          # Pinned Python packages
└── README.md
```

---

## 3. Dataset Sources & Usability

| Dataset | Role in FloodGuard |
| --- | --- |
| `hotspots_gcc_2015.parquet`, `hotspots_kancheepuram_2015.parquet`, `hotspots_tiruvallur_2015.parquet` | **ML target & points:** 658 Greater Chennai Metro rows (8 out-of-metro/bad-coord Tiruvallur rows excluded); 530 clean non-conflicting `Low`/`High` rows used for binary training. |
| `irs_flood_extent_2005.parquet`, `hotspots_irs_2005.parquet` | **Strictly pre-event features:** 2005 flood polygons (4 invalid geometries repaired) and 200 surveyed depths. |
| `nrsc_flood_extent_2015.parquet` | **Ablation diagnostic only:** Same 2015 flood event — NOT used in deployed model. |
| `hotspots_gcc_nem2020.parquet` | **Future temporal sanity check only:** 53 presence-only 2020 hotspots (5 years after training labels). |
| `srg_rain.parquet` (1975–2026), `gcc_rain_gauge_panel.parquet` (2021–2023), `POWER_Point_Daily` (2020–2023) | **Rainfall severity layer (non-ML):** `srg_rain` anchors empirical percentiles; NASA POWER is reported for comparison only (coarse grid smooths peaks: 141 mm vs 639 mm gauge). |
| `reports_scrubbed.parquet`, `rainfall_statewise_daily_imd.csv`, `tn_rain_stations.*`, `hotspots_vellore_2015.parquet` | **Excluded** (documented in [dataset_feasibility_report.md](reports/dataset_feasibility_report.md)): insufficient/noisy labels, state-level only, single-day snapshot, or outside Chennai. |

---

## 4. Features Used by the Deployed Model (`Refined_V2_LowConfound`, 7 features)

Derived automatically by the backend from `(latitude, longitude)`:

1. `latitude` — WGS84 latitude (degrees)
2. `longitude` — WGS84 longitude (degrees)
3. `in_flood_2005` — `1` if strictly inside a 2005 IRS flood polygon, else `0`
4. `dist_to_flood_2005_m` — distance (meters) to nearest 2005 flood polygon boundary
5. `nearest_flood_2005_poly_area_km2` — area (km²) of nearest 2005 flood polygon
6. `flood_2005_area_1000m_pct` — % of 1 km radius circle mapped as flooded in 2005
7. `hotspot_2005_idw_depth_k3` — IDW mean depth of 3 nearest 2005 surveyed points **within 5 km** (`null` outside 5 km; handled by the pipeline's training-fold median imputer and flagged in `data_quality_notes`)

**Unavailable features (NOT fabricated):** DEM elevation, slope, stormwater drainage network/capacity, rivers/lakes layer, land-use/impervious surface, water-level time series, and continuous hourly (`1h/3h/6h`) rainfall.

---

## 5. Model Selection & Validation Results

Evaluated with **5-fold outer / 3-fold inner nested `StratifiedGroupKFold`** on `spatial_block_3km` (3 km × 3 km grid cells — zero neighboring street leakage):

- **Primary Binary (`Low` 270 vs `High` 260, `n = 530`, `Refined_V2_LowConfound`):**
  - **RandomForest ★ (deployed):** Accuracy `0.608` | Precision `0.590` | **Recall `0.658`** | **F1 `0.622`** | **PR-AUC `0.600` (±0.104)** | ROC-AUC `0.620`
  - **Confusion matrix:** `[[151, 119], [89, 171]]`
- **GCC-Only Single-Agency Control (`n = 326`, uniform `<2 ft` vs `≥3 ft`):**
  - **RandomForest ★:** Accuracy `0.659` | Precision `0.545` | **Recall `0.629`** | **F1 `0.584`** | **PR-AUC `0.574`** | **ROC-AUC `0.687`**
- **Suburbs 3-Class Diagnostic (`n = 307`):** Best macro F1 was `0.451` (too weak for deployment; binary selected instead).
- See [stage3_refinement_report.md](reports/refined/stage3_refinement_report.md) for full before-vs-after comparisons (including why removing `hotspot_2005_within_5km` exposed original Logistic Regression's confounding) and fold-by-fold metrics (Fold 5 dropped to `PR-AUC 0.481`).

---

## 6. Local Setup & Running the API

### Install dependencies
```bash
# macOS arm64 (needed by xgboost):
brew install libomp

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configure environment (optional)
```bash
cp .env.example .env
# Edit FLOODGUARD_CORS_ORIGINS if your frontend runs on another port/domain
```

### Run pipeline (optional — artifacts are already generated)
```bash
python3 src/preprocessing.py
python3 src/feature_engineering.py
python3 src/rainfall_severity.py
python3 src/train_refined.py
python3 src/evaluate_refined.py
```

### Start FastAPI backend locally
```bash
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

- **Base API URL:** `http://localhost:8000`
- **Interactive Swagger docs:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

### Run API tests
```bash
python3 -m pytest tests/test_api.py -v
```

---

## 7. Frontend Integration Guide (API Reference)

### Endpoints
| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Basic API metadata, version, active model info, and prototype notice |
| `GET` | `/health` | Readiness check (`200 ok` or `503 degraded` if model fails to load) |
| `POST` | `/predict` | Computes 7 spatial features from lat/lon, runs ML susceptibility + rainfall rules, returns combined risk |

### CORS
Controlled via `FLOODGUARD_CORS_ORIGINS` (comma-separated). Defaults to:
`http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173`

### `POST /predict` — Request Schema
| Field | Type | Required | Constraints |
| --- | --- | --- | --- |
| `latitude` | `number` | Yes | `-90..90`; Greater Chennai Metro domain: `12.50..13.70` |
| `longitude` | `number` | Yes | `-180..180`; Greater Chennai Metro domain: `79.50..80.50` |
| `rainfall_24h_mm` | `number` | Yes | `>= 0` (24-hour accumulated rainfall in mm) |
| `spatial_features` | `object` | No | Optional override for the 5 non-coordinate model features (frontend should normally **omit** this) |

#### Example Request ([api/samples/request_high_risk.json](api/samples/request_high_risk.json))
```json
{
  "latitude": 13.0213,
  "longitude": 80.2231,
  "rainfall_24h_mm": 75.0
}
```

#### Example `curl`
```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"latitude": 13.0213, "longitude": 80.2231, "rainfall_24h_mm": 75.0}'
```

#### Example Response ([api/samples/response_high_risk.json](api/samples/response_high_risk.json))
```json
{
  "location": {
    "latitude": 13.0213,
    "longitude": 80.2231
  },
  "susceptibility": {
    "predicted_class": "High",
    "relative_score_high": 0.9018,
    "model_name": "RandomForest",
    "feature_set": "Refined_V2_LowConfound",
    "feature_count": 7,
    "is_calibrated_probability": false,
    "note": "Uncalibrated relative severity score (Low vs High) among reported Chennai flood hotspots — NOT a real-world probability of flooding."
  },
  "rainfall": {
    "rainfall_24h_mm": 75.0,
    "rainfall_severity": "High",
    "imd_sub_category": "Heavy Rain (64.5-115.5 mm)",
    "rule_basis": "75.0 mm/24h meets/exceeds 64.5 mm (IMD Heavy Rain; ~srg_rain rainy-day p95).",
    "extreme_advisory": null,
    "is_ml_prediction": false
  },
  "overall_risk": {
    "overall_risk": "High",
    "method": "transparent_rule_matrix",
    "disclaimer": "Overall risk combines ML-predicted static location susceptibility with rule-based 24-hour rainfall severity. It is NOT a calibrated real-world probability of flooding."
  },
  "contributing_factors": [
    "Distance to nearest 2005 mapped flood extent: 926 m.",
    "0.3% of the area within a 1 km radius was mapped as flooded in 2005.",
    "Nearest 2005 flood polygon covers 0.085 km².",
    "Nearby 2005 surveyed flood depth (IDW k=3 within 5 km): 4.38 units.",
    "Rainfall rule: 75.0 mm/24h meets/exceeds 64.5 mm (IMD Heavy Rain; ~srg_rain rainy-day p95)."
  ],
  "computed_features": {
    "latitude": 13.0213,
    "longitude": 80.2231,
    "in_flood_2005": 0.0,
    "dist_to_flood_2005_m": 926.24,
    "nearest_flood_2005_poly_area_km2": 0.0851,
    "flood_2005_area_1000m_pct": 0.31,
    "hotspot_2005_idw_depth_k3": 4.38
  },
  "feature_source": "backend_derived_2005_reference_layers",
  "data_quality_notes": [],
  "limitations": [ "..." ]
}
```

#### Error Responses
- **`422 Unprocessable Content`** — missing field, negative rainfall, invalid WGS84 coordinates, incomplete manual `spatial_features` override, or coordinates outside Greater Chennai Metro (`12.50–13.70°N, 79.50–80.50°E`). Example: [response_error_out_of_domain.json](api/samples/response_error_out_of_domain.json).
- **`503 Service Unavailable`** — returned by `/health` and `/predict` when the saved model pipeline fails to load.

---

## 8. Limitations & Future Improvements

- **No true non-flood ("safe") class:** Model only estimates `Low` vs `High` historical severity among *reported* flood hotspots.
- **Modest generalization (`~61–66%` accuracy; Fold 5 PR-AUC `0.481`):** Primarily constrained by missing terrain/infrastructure variables.
- **Uncalibrated scores:** Display `relative_score_high` as a **score / indicator**, never as `"90% chance of flooding"`.
- **High-impact next upgrades:**
  1. Add **SRTM DEM elevation, slope, flow accumulation**, **OpenStreetMap waterways/lakes**, **GCC stormwater drain network**, and **land-use / impervious surface** layers.
  2. Gather **multi-monsoon dated flood event logs** (or multi-date SAR flood maps) paired with station-level hourly rainfall to train a true dynamic forecasting model.
  3. Add **probability calibration** (Platt / isotonic scaling) only once held-out multi-event ground truth is available.
