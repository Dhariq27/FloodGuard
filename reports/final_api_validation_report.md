# FloodGuard — Final Pre-Integration API Validation Report

> **Date:** 2026-12-20
> **Deployed Model Verified:** `RandomForest` (`Refined_V2_LowConfound`, 7 features) from `models/refined/best_model_pipeline.joblib`
> **API Endpoint Under Test:** `api.main:app` (`GET /`, `GET /health`, `POST /predict`)
> **Overall Status:** **PASSED** (all 7 validation checks passed; prototype disclaimers and real-world limitations verified intact).

---

## 1. Summary Checklist

| # | Validation Requirement | Result | Key Evidence |
| --- | --- | :---: | --- |
| 1 | Test ≥ 5 different Chennai locations | **PASS** | 7 diverse Greater Chennai Metro locations tested (`200 OK`) |
| 2 | Test inside & outside historical 2005 flood extents | **PASS** | Kalaignar nagar (`in_flood_2005 = 1`, `0.0 m`) vs. 6 locations outside (`in_flood_2005 = 0`, `56 m – 22,109 m`) |
| 3 | Test locations with no nearby historical hotspots | **PASS** | Tambaram & Chengalpattu return `hotspot_2005_idw_depth_k3: null` with explicit warning in `data_quality_notes` |
| 4 | Missing spatial features handled without arbitrary defaults | **PASS** | Incomplete manual override rejected (`422`); `null` depth imputed only inside fitted `SimpleImputer(strategy="median")` (`0.633`) |
| 5 | Rainfall severity thresholds & 3×3 risk matrix | **PASS** | **14 / 14** boundary values + **9 / 9** risk matrix cells match `rainfall_severity_config.json` |
| 6 | Exact 7 features in exact training order & format | **PASS** | Spy on `model.predict(X)` verified exact list/order/dtypes; **0.000000 diff** vs. training parquet row `gcc2015_21` |
| 7 | Meaningful error messages for invalid/unsupported inputs | **PASS** | **12 / 12** invalid/missing/out-of-domain cases return `422` with clear actionable messages |

---

## 2. Multi-Location Live Tests (7 Greater Chennai Locations)

| Location | Input `(lat, lon, rain mm)` | `in_flood_2005` | `dist_to_flood_2005_m` | `area_1000m_pct` | `idw_depth_k3` | Susceptibility (`score`*) | Rain Severity (IMD) | Overall Risk | Data Quality Note |
| --- | --- | :---: | ---: | ---: | ---: | --- | --- | :---: | --- |
| **Saidapet** (core Chennai) | `(13.0213, 80.2231, 75.0)` | 0 | 926.2 m | 0.31% | 4.380 | `High` (`0.902`) | `High` (Heavy) | **High** | — |
| **Kalaignar nagar** *(inside 2005 extent)* | `(13.1741, 80.2968, 45.0)` | **1** | **0.0 m** | 20.51% | 1.130 | `High` (`0.872`) | `Medium` (Moderate) | **High** | — |
| **Sathya Moorthy Nagar** *(outside, near 2005)* | `(13.1163, 80.2673, 10.0)` | 0 | 224.2 m | 10.62% | 0.968 | `Low` (`0.316`) | `Low` (Light) | **Low** | — |
| **Velachery** (South Chennai) | `(12.9815, 80.2180, 120.0)` | 0 | 937.3 m | 0.24% | 0.387 | `Low` (`0.424`) | `High` (Very Heavy) | **Medium** | — |
| **Ambattur** (NW Chennai) | `(13.1143, 80.1548, 25.0)` | 0 | 550.4 m | 11.98% | 0.889 | `Low` (`0.457`) | `Medium` (Moderate) | **Low** | — |
| **Tambaram** *(>5 km from 2005 depth pts)* | `(12.9249, 80.1000, 12.0)` | 0 | 56.1 m | 50.02% | **`null`** | `High` (`0.767`) | `Low` (Light) | **Medium** | Flagged (>5 km) |
| **Chengalpattu** *(far edge, no nearby 2005)* | `(12.6819, 79.9888, 210.0)` | 0 | **22,108.9 m** | 0.00% | **`null`** | `High` (`0.572`) | `High` (Extremely Heavy) | **High** | Flagged (>5 km) |

*\*`relative_score_high` is always flagged `is_calibrated_probability: false` — it is NOT a real-world probability of flooding.*

> **Important Real-World Observation (Velachery):** Velachery is widely known to experience waterlogging during severe monsoons, yet the model scored `(12.9815, 80.2180)` as `Low` (`0.424`, raised to `Medium` overall risk by `120 mm` rainfall). Why? Because its nearest 2005 surveyed point had shallow depth (`0.387`) and the dataset lacks **DEM elevation, lake-basin topography, and stormwater drainage** features. Frontend teams should display the disclaimer clearly and avoid treating low scores as guarantees of safety.

---

## 3. Missing Spatial Feature Handling Check

- **Pipeline Imputer Verified (`pipeline.named_steps["imputer"]`):**
  - Strategy: `median` (fitted strictly during training, never hardcoded magic constants).
  - Exact fitted medians: `latitude: 13.0499`, `longitude: 80.2168`, `in_flood_2005: 0.0`, `dist_to_flood_2005_m: 626.76`, `nearest_flood_2005_poly_area_km2: 0.8662`, `flood_2005_area_1000m_pct: 3.808`, `hotspot_2005_idw_depth_k3: 0.633`.
- **When location is `> 5 km` from any 2005 surveyed depth point (Tambaram, Chengalpattu):**
  - API outputs `"hotspot_2005_idw_depth_k3": null` (does **not** return a fabricated value) and populates `data_quality_notes`:
    > `"Location is >5 km from any 2005 surveyed Chennai depth point; hotspot_2005_idw_depth_k3 cannot be computed directly and is handled by the pipeline's training-fold median imputer (not fabricated)."`
- **Manual `spatial_features` override checks:**
  - Missing a required field (`flood_2005_area_1000m_pct`): **HTTP `422`** (`body.spatial_features.flood_2005_area_1000m_pct: Field required`).
  - Explicit `hotspot_2005_idw_depth_k3: null`: **HTTP `200`**, preserves `null` in `computed_features`, and emits explicit `data_quality_notes` warning.

---

## 4. Rainfall Severity Thresholds & Risk Matrix Verification

### 14 / 14 Exact Boundary Tests — **PASS**
| `rainfall_24h_mm` | Severity | IMD Sub-Category | Extreme Advisory | Status |
| ---: | :---: | --- | :---: | :---: |
| `0.0` | Low | No Rain / Trace (`<2.5 mm`) | `None` | PASS |
| `2.4` | Low | No Rain / Trace (`<2.5 mm`) | `None` | PASS |
| `2.5` | Low | Light Rain (`2.5-15.5 mm`) | `None` | PASS |
| `15.5` | Low | Light Rain (`2.5-15.5 mm`) | `None` | PASS |
| `15.6` | Low | Moderate Rain (`15.6-64.4 mm`) | `None` | PASS |
| `24.9` | Low | Moderate Rain (`15.6-64.4 mm`) | `None` | PASS |
| **`25.0`** | **Medium** | Moderate Rain (`15.6-64.4 mm`) | `None` | PASS |
| `64.4` | Medium | Moderate Rain (`15.6-64.4 mm`) | `None` | PASS |
| **`64.5`** | **High** | Heavy Rain (`64.5-115.5 mm`) | `None` | PASS |
| `115.5` | High | Heavy Rain (`64.5-115.5 mm`) | `None` | PASS |
| **`115.6`** | High | Very Heavy Rain (`115.6-204.4 mm`) | `None` | PASS |
| `204.4` | High | Very Heavy Rain (`115.6-204.4 mm`) | `None` | PASS |
| **`204.5`** | High | Extremely Heavy Rain (`>=204.5 mm`) | **Active** | PASS |
| `639.0` | High | Extremely Heavy Rain (`>=204.5 mm`) | **Active** | PASS |

### 9 / 9 Overall Risk Matrix Cells — **PASS**
| Susceptibility \ Rainfall | Low (`<25 mm`) | Medium (`25–64.4 mm`) | High (`≥64.5 mm`) |
| --- | :---: | :---: | :---: |
| **Low** | Low (PASS) | Low (PASS) | Medium (PASS) |
| **Medium** | Low (PASS) | Medium (PASS) | High (PASS) |
| **High** | Medium (PASS) | High (PASS) | High (PASS) |

---

## 5. Model Feature Contract & Training Parity Check

- **Pipeline steps:** `['imputer', 'clf']` (`n_features_in_ = 7`)
- **Input shape passed to `model.predict(X)`:** `[1, 7]`
- **Exact column order match (`feature_columns.json` == runtime `X.columns`):** **`True`**
- **Parity check on training record `gcc2015_21` (`Kalaignar nagar`, `13.1741, 80.2968`):**

| # | Feature Column | Dtype | Training Parquet Value | API Computed Value | Abs Diff | Match |
| :---: | --- | :---: | ---: | ---: | ---: | :---: |
| 1 | `latitude` | `float64` | `13.1741` | `13.1741` | `0.000000` | PASS |
| 2 | `longitude` | `float64` | `80.2968` | `80.2968` | `0.000000` | PASS |
| 3 | `in_flood_2005` | `int64` | `1.0` | `1.0` | `0.000000` | PASS |
| 4 | `dist_to_flood_2005_m` | `float64` | `0.0` | `0.0` | `0.000000` | PASS |
| 5 | `nearest_flood_2005_poly_area_km2` | `float64` | `1.9571` | `1.9571` | `0.000000` | PASS |
| 6 | `flood_2005_area_1000m_pct` | `float64` | `20.507` | `20.507` | `0.000000` | PASS |
| 7 | `hotspot_2005_idw_depth_k3` | `float64` | `1.13` | `1.13` | `0.000000` | PASS |

---

## 6. Error Handling Verification (12 / 12 Returned Clear `422`)

| Test Case | HTTP Status | Returned Error Message |
| --- | :---: | --- |
| Missing `rainfall_24h_mm` | `422` | `body.rainfall_24h_mm: Field required` |
| Missing `latitude` | `422` | `body.latitude: Field required` |
| String `latitude` (`"north"`) | `422` | `body.latitude: Input should be a valid number, unable to parse string as a number` |
| `latitude > 90` (`95.0`) | `422` | `body.latitude: Input should be less than or equal to 90` |
| `latitude < -90` (`-91.0`) | `422` | `body.latitude: Input should be greater than or equal to -90` |
| `longitude > 180` (`181.0`) | `422` | `body.longitude: Input should be less than or equal to 180` |
| `longitude < -180` (`-185.0`) | `422` | `body.longitude: Input should be greater than or equal to -180` |
| Negative rainfall (`-0.1`) | `422` | `body.rainfall_24h_mm: Input should be greater than or equal to 0` |
| Bengaluru (`12.9716, 77.5946`) | `422` | `Coordinates (12.9716, 77.5946) lie outside the Greater Chennai Metro model domain (lat 12.5-13.7, lon 79.5-80.5).` |
| Mumbai (`19.0760, 72.8777`) | `422` | `Coordinates (19.0760, 72.8777) lie outside the Greater Chennai Metro model domain (lat 12.5-13.7, lon 79.5-80.5).` |
| South of bbox (`12.40, 80.10`) | `422` | `Coordinates (12.4000, 80.1000) lie outside the Greater Chennai Metro model domain (lat 12.5-13.7, lon 79.5-80.5).` |
| East ocean edge (`13.08, 80.60`) | `422` | `Coordinates (13.0800, 80.6000) lie outside the Greater Chennai Metro model domain (lat 12.5-13.7, lon 79.5-80.5).` |

*(Additionally verified earlier in `tests/test_api.py`: model load failure returns HTTP `503` on both `/health` and `/predict`, and CORS headers work for `http://localhost:5173`.)*

---

## 7. Ready for Frontend Integration

The API passes all functional, data-contract, boundary, and error-handling checks for **prototype frontend integration**. Keep displaying:
1. `relative_score_high` as an **uncalibrated relative score** (not `"% flood probability"`).
2. `data_quality_notes` whenever present (especially for suburbs `> 5 km` from 2005 surveyed Chennai depth points).
3. `limitations` / prototype notice — this prototype does not incorporate elevation, drainage, or real-time water levels and cannot guarantee dry conditions for low-scoring locations (as illustrated by Velachery).
