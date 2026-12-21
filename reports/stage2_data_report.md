# FloodGuard ML — Stage 2: Preprocessing, Feature Engineering & Rainfall Layer Report

> **Status:** Complete (no ML model trained yet).
> **Architecture:** Option 1 — Hybrid FloodGuard (keeps **ML location susceptibility** and **rule-based 24h rainfall severity** strictly separate).

---

## 1. Deliverables Generated

### Python Scripts (`src/`)
| File | Purpose |
| --- | --- |
| [preprocessing.py](file:///Users/mohammeddhariqib/Flood_Guard_Model/src/preprocessing.py) | Cleans and harmonizes the 3 Greater Chennai 2015 hotspot files, repairs invalid 2005 polygon geometries, cleans 2005/2020 reference layers, and cleans all 3 rainfall datasets independently. Saves `reports/preprocessing_audit.json`. |
| [feature_engineering.py](file:///Users/mohammeddhariqib/Flood_Guard_Model/src/feature_engineering.py) | Projects WGS84 coordinates into a local Chennai metric plane (meters, `<0.1%` error), computes distance/buffer/IDW spatial features using `shapely.STRtree`, assigns 3 km × 3 km spatial validation blocks, checks NEM 2020 overlap, and exports `feature_manifest.json`. |
| [rainfall_severity.py](file:///Users/mohammeddhariqib/Flood_Guard_Model/src/rainfall_severity.py) | Standalone **non-ML** rainfall severity layer. Computes empirical percentiles across `srg_rain`, `gcc_rain_gauge_panel`, and `POWER_Point_Daily`, saves `rainfall_severity_config.json`, and exposes `classify_rainfall_24h()` + `combine_risk()` for FastAPI. |

### Cleaned & Processed Datasets (`datasets/processed/`)
| File | Rows × Cols | Contents |
| --- | --- | --- |
| `hotspots_2015_harmonized.parquet` / `.csv` | 658 × 17 | Cleaned GCC + Kancheepuram + Tiruvallur 2015 hotspots with harmonized labels and centroid quality flags. |
| `hotspots_tiruvallur_2015_excluded.csv` | 8 rows | Audit trail of the 8 excluded Tiruvallur points (4 geocoding errors + 4 distant western Pallipet points). |
| `features_hotspots_2015.parquet` / `.csv` | 658 × 37 | Final Stage 2 feature table ready for Stage 3 modeling (includes metadata, targets, CV groups, and engineered spatial features). |
| `feature_manifest.json` | — | Single source of truth listing feature groups, recommended ablation sets, excluded leakage columns, and unavailable features. |
| `hotspots_irs_2005_clean.parquet` | 200 × 5 | Cleaned 2005 surveyed flood depth points (pre-event reference layer; 124 missing `location` filled with `"Unknown"`). |
| `hotspots_gcc_nem2020_clean.parquet` | 53 × 4 | Cleaned NEM 2020 presence-only hotspots (**reserved for future validation**, NOT used as features). |
| `nem2020_reference_check.csv` | 53 × 7 | Distance from each NEM 2020 hotspot to its nearest 2015 hotspot (**43 / 53 within 1 km!**). |
| `nrsc_flood_extent_2015_clean.parquet` | 4,001 × 5 | Validated 2015 satellite flood extent polygons (`0` invalid geometries). |
| `irs_flood_extent_2005_clean.parquet` | 235 × 3 | Validated 2005 flood extent polygons (**4 invalid geometries repaired** with `shapely.make_valid`). |
| `rainfall_gcc_clean.parquet` | 34,050 × 7 | Cleaned GCC automatic rain gauge panel (`-1` sentinels → `NaN`). |
| `rainfall_srg_clean.parquet` | 662,897 × 5 | Cleaned 42-year SRG dataset (trailing `Z` stripped; **7 duplicate `(station, date)` pairs** on `2021-08-12` resolved by keeping the later measurement hour). |
| `rainfall_power_clean.parquet` | 1,156 × 4 | Cleaned NASA POWER MERRA-2 daily series (`-999` → `NaN`, 9 header lines skipped). |
| `rainfall_severity_config.json` | — | Threshold definitions, source percentile comparisons, and hybrid risk matrix for FastAPI. |

---

## 2. Feature Descriptions & Data Dictionary (`features_hotspots_2015`)

### A. Metadata, Targets & Validation Groups (NOT model inputs)
| Column | Type | Description |
| --- | --- | --- |
| `record_id` | str | Unique ID (`gcc2015_*`, `kan2015_*`, `tir2015_*`). |
| `source_dataset` | str | Original file name. **Do NOT use as a feature** — encodes municipality label-scale bias. |
| `event_year` | int | Always `2015`. |
| `admin_area` | str | Municipality zone/taluka (`GCC_Zone_01..15`, `Kanch_*`, `Tiruv_*`). Useful for `GroupKFold`. |
| `sub_area` | str | Ward or local municipality name. |
| `location_name` | str | Street/locality text description (free text, not encoded yet). |
| `vuln_raw` | str | Original raw label string before harmonization. |
| `is_gcc_core` | int | `1` if from GCC 2015, `0` otherwise. **Do NOT use as a feature** (schema bias). |
| `vuln_4class` | str | Standardized 4-tier label: `Low`, `Medium`, `High`, `Very High`. |
| `vuln_3class` | str | 3-tier target (`Very High` merged into `High`): `Low`, `Medium`, `High`. |
| `vuln_binary` | str/NaN | Binary target (`Low` vs `High`, excluding 115 `Medium` rows). |
| `coord_cluster_size` | int | Number of rows sharing the exact same rounded coordinate (~0.11 m). |
| `unique_3class_at_coord` | int | Number of distinct `vuln_3class` labels at that coordinate. |
| `has_conflicting_3class_at_coord` | int | `1` if identical coordinates carry **conflicting** 3-class labels (24 rows). |
| `is_collapsed_centroid` | int | `1` if >1 row shares the exact same coordinate (56 rows, all in Tiruvallur). |
| `is_clean_nonconflicting_coord` | int | `1` for the **634 rows** without contradictory labels at the same coordinate. |
| `spatial_block_3km` | str | 3 km × 3 km grid ID (**177 blocks**, mean 3.7 rows/block, max 34) for **location-aware CV**. |

### B. Engineered Features — Grouped by Leakage Safety

**Group 1 — Core Geography (`core_geo`, 4 features)**
- `latitude`, `longitude`: WGS84 coordinates.
- `x_km`, `y_km`: Local metric coordinates (km east/north of Chennai center `13.0827°N, 80.2707°E`).

**Group 2 — Historical 2005 Flood Extent (`historical_2005_extent`, 6 features — STRICTLY pre-event, 10 years BEFORE 2015)**
- `in_flood_2005` (0/1): Strictly inside an `irs_flood_extent_2005` polygon (`12.0%` positive).
- `dist_to_flood_2005_m` (float, m): Distance to nearest 2005 flood polygon boundary (`0` if inside).
- `nearest_flood_2005_poly_area_km2` (float, km²): Area of the nearest 2005 flood patch.
- `flood_2005_area_500m_pct`, `flood_2005_area_1000m_pct`, `flood_2005_area_2000m_pct` (float, 0–100%): Percentage of land within a 500 m / 1 km / 2 km circle flooded in 2005 (`40.3%` / `62.2%` / `77.5%` > 0).

**Group 3 — Historical 2005 Surveyed Depths (`historical_2005_hotspots`, 5 features — STRICTLY pre-event)**
- `dist_to_hotspot_2005_m` (float, m): Distance to nearest 2005 surveyed hotspot.
- `hotspot_2005_count_500m`, `hotspot_2005_count_1000m` (int): Count of 2005 hotspots within 500 m / 1 km.
- `hotspot_2005_within_5km` (0/1): `1` if any 2005 surveyed point lies within 5 km (`71.9%` of rows).
- `hotspot_2005_idw_depth_k3` (float, `185` NaNs): Inverse-distance-weighted mean depth of the 3 nearest 2005 hotspots **only when within 5 km** (left `NaN` otherwise — no invented depth!). *Caution: watch for `Medium` confounding (see Section 4 below).*

**Group 4 — Same-Event 2015 Flood Extent (`same_event_2015_extent_CAUTION`, 5 features — ablation only!)**
- `in_flood_2015` (0/1, `19.5%` positive), `dist_to_flood_2015_m`, `nearest_flood_2015_poly_area_km2`, `flood_2015_area_500m_pct` (`72.8%` > 0), `flood_2015_area_1000m_pct` (`80.9%` > 0).
- **Why flagged:** Derived from the **same December 2015 flood event** as the target labels. Stage 3 must compare **Feature Set A (2005 pre-event only)** vs. **Feature Set B (with 2015 extent)** separately.

### C. Unavailable Features (NOT Fabricated)
`elevation_m`, `slope_deg`, `dist_to_water_body_m`, `dist_to_drainage_m` / `drain_capacity`, `land_use` / `impervious_surface_pct`, continuous `hourly_rainfall` (`1h / 3h / 6h`), and `water_level_m` are **not present** in any uploaded dataset and were **not** invented.

---

## 3. Class Distribution Report

### All 658 Harmonized Rows vs. Source Dataset (MAJOR FINDING)

| Source Dataset | Low | Medium | High | Very High | Total | **% Medium** |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `hotspots_gcc_2015` | 202 | **1** | 86 | 38 | 327 | **0.3%** |
| `hotspots_kancheepuram_2015` | 29 | **54** | 28 | 28 | 139 | **38.8%** |
| `hotspots_tiruvallur_2015` | 42 | **60** | 72 | 18 | 192 | **31.3%** |
| **Total (All 658)** | **273** | **115** | **186** | **84** | **658** | **17.5%** |

After merging `Very High → High` (**3-class**):
- **All 658 rows:** `Low = 273 (41.5%)`, `Medium = 115 (17.5%)`, `High = 270 (41.0%)`
- **Clean non-conflicting coords (634 rows):** `Low = 270 (42.6%)`, `Medium = 104 (16.4%)`, `High = 260 (41.0%)`
- **Binary (`Low` vs `High`, excluding `Medium`):**
  - Across all 3 sources (clean): **`Low = 270 (50.9%)`, `High = 260 (49.1%)`** (530 rows — nearly perfectly balanced!)
  - Inside GCC only (single agency, uniform `<2ft` vs `>=3ft` scale): **`Low = 202 (62.0%)`, `High = 124 (38.0%)`** (326 rows)

### Crucial Limitation: No True "Non-Flood / Safe" Class
Every row in these datasets is a **reported flood hotspot**. We do **not** have verified negative ("never floods") locations. Do **not** randomly sample unlabelled city streets and call them "safe" — many unrecorded streets still waterlog. Therefore, this model predicts **relative historical severity among flood-prone locations**, *not* whether an arbitrary street will remain dry.

---

## 4. Data Quality & Leakage Assessment

1. **Municipality Label-Schema Confounding (CRITICAL):**
   - `hotspots_gcc_2015` skipped the `2–3 ft (Medium)` tier (`1 / 327` = 0.3% Medium), whereas Kancheepuram (`38.8%`) and Tiruvallur (`31.3%`) actively used `Medium`.
   - **Verified evidence from feature medians by class:**
     | Feature | `Low` median | `Medium` median | `High` median |
     | --- | ---: | ---: | ---: |
     | `dist_to_hotspot_2005_m` | `917.6 m` | **`9,865.6 m`** | `937.7 m` |
     | `flood_2015_area_500m_pct` | `24.1%` | **`1.2%`** | `10.4%` |
     | `dist_to_flood_2015_m` | `61.2 m` | **`362.1 m`** | `116.5 m` |
   - Because 2005 hotspots only cover core Chennai (GCC), a pooled 3-class model would cheat by predicting **`Medium` whenever a location is outside core Chennai**!
   - Also note the **Simpson's paradox** in `flood_2015_area_500m_pct`: `Low` has *higher* median flooded area (`24.1%`) than `High` (`10.4%`) because `gcc_2015` accounts for 74% of all `Low` points and sits inside densely mapped central Chennai.
2. **Collapsed Geocoded Centroids (Tiruvallur):**
   - **56 rows** share exact rounded town-centroid coordinates (e.g., 11 distinct Ponneri villages pinned at `13.33783, 80.192901`; 2 Gummidipoondi villages pinned at Chennai city center `13.08268, 80.27072`).
   - **24 of those rows have conflicting 3-class labels** at the exact same `(lat, lon)`. We flagged them (`is_clean_nonconflicting_coord`) so Stage 3 can exclude or test sensitivity cleanly without silently altering data.
3. **Excluded Out-of-Region Rows (Tiruvallur):**
   - 4 clear geocoding errors (`lat < 12.55`, e.g., southern TN at `9.67°N`) + 4 distant western Tiruvallur (`Pallipet`, `lon < 79.5°E`) logged in `hotspots_tiruvallur_2015_excluded.csv`.
4. **Excluded Direct Target-Leakage Columns:**
   - `inundation_level`, `inundation_ft`, `vhvul_ab5f`, `hvul_3to5f`, `mvul_2to3f`, `lvul_less2`, and `inundation` free text (direct 1:1 encodings of the target).
   - `hotspots_gcc_nem2020` (occurs 5 years *after* 2015 — reserved for validation, never used as input).
   - No global 2015 hotspot-density or neighbour-label averages computed across train+test.
5. **Geometry Repair:** 4 invalid polygons in `irs_flood_extent_2005` repaired cleanly via `shapely.make_valid`; 0 invalid in `nrsc_flood_extent_2015`.
6. **Spatial Validation:** 177 grid blocks of 3 km × 3 km (`spatial_block_3km`) + `admin_area` ready for `GroupKFold` so neighboring streets cannot leak between train and test.

---

## 5. Rainfall Severity Layer Thresholds (Separate, Non-ML)

### Empirical Source Comparison (24-hour Rainfall, mm)

| Dataset | Valid Obs | Zero-Rain % | Rainy (`≥2.5 mm`) p50 | **p75** | **p90** | **p95** | **p99** | Max (mm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `srg_rain` (1975–2026, 42 yrs) | 662,897 | 79.0% | 11.4 | **25.0** | 46.6 | **66.0** | 123.0 | 494.2 |
| `srg_rain` (post-2000) | 423,061 | 79.8% | 11.8 | **25.0** | 46.4 | **65.0** | 120.0 | 494.2 |
| `gcc_rain_gauge_panel` (2021–2023) | 17,208 | 69.1% | 13.8 | **29.4** | 57.0 | **86.7** | 152.0 | 639.0 |
| `POWER_Point_Daily` (MERRA-2 grid) | 1,156 | **19.7%** | 7.5 | **14.5** | 27.6 | **42.1** | 74.4 | **141.1** |

- **Why NASA POWER is NOT used to set street-level thresholds:** As a coarse `0.5° × 0.625°` reanalysis cell, it spreads light drizzle across days (only 19.7% zero-rain vs 79.0% at gauges) and severely smooths localized cloudburst peaks (`141.1 mm` max vs `639.0 mm` at Meenambakkam gauge on `2023-12-04`).
- **Why `gcc_rain_gauge_panel` percentiles run higher than `srg_rain`:** Short 2.3-year active window (`Aug 2021 – Dec 2023`) containing intense northeast monsoons + Cyclone Michaung, and **49.5% missing** overall (100% null in 2020).

### Chosen 24-Hour Rainfall Severity Rules (`rainfall_severity.py`)
| Tier | 24h Rainfall Range | Grounding |
| --- | --- | --- |
| **Low** | `< 25.0 mm` | Below `srg_rain` rainy-day **p75 (`25.0 mm`)** (and below GCC rainy-day p75 `29.4 mm`). |
| **Medium** | `25.0 – 64.4 mm` | Between `srg_rain` rainy-day **p75** and **IMD Heavy Rainfall cutoff (`64.5 mm`)**. |
| **High** | `≥ 64.5 mm` | Matches **IMD Heavy Rainfall** exactly AND `srg_rain` rainy-day **p95 (`65–66 mm`)**. Reports IMD sub-tiers: *Heavy (`64.5–115.5`)*, *Very Heavy (`115.6–204.4`)*, *Extremely Heavy (`≥ 204.5`)*. |

### Hybrid Overall Risk Matrix (FastAPI Ready, Non-ML)
| ML Susceptibility \ 24h Rain | Low (`<25 mm`) | Medium (`25–64.4 mm`) | High (`≥64.5 mm`) |
| --- | :---: | :---: | :---: |
| **Low** | Low | Low | Medium |
| **Medium** | Low | Medium | High |
| **High** | Medium | High | High |

*(Explicit API disclaimer: overall risk is a transparent heuristic rule matrix combining static susceptibility with 24h rainfall severity — **not** a calibrated real-world probability of flooding.)*

---

## 6. Recommendation: Three-Class vs. Binary Classification for Stage 3

**Do NOT force a pooled 3-class model on all 658 rows as your primary model.**

Why:
1. **`gcc_2015` has only 1 `Medium` row (0.3%)**, while Kancheepuram/Tiruvallur have 31%–39%.
2. A pooled 3-class model will learn *"inside core Chennai → Low/High; outside core Chennai → Medium"*, which is **agency-labeling bias, not flood physics**.

**Recommended Stage 3 Plan:**
1. **Primary Model — Binary Classification (`Low` vs `High`, excluding `Medium`):**
   - Clean non-conflicting dataset: **530 rows (`270 Low` / `260 High`)**, naturally balanced across all 3 municipalities.
   - **Also benchmark GCC-only (`202 Low` vs `124 High`, 326 rows)** as a strict single-agency control where labeling thresholds (`<2 ft` vs `>=3 ft`) are 100% uniform.
   - Run **ablation** on Feature Set A (2005 pre-event only) vs. Feature Set B (+ 2015 NRSC extent) using **3 km spatial `GroupKFold`** CV.
   - Compare Logistic Regression, Random Forest, and XGBoost honestly (remembering **recall for `High`** matters most!).
2. **Optional Diagnostic — 3-Class (`Low` / `Medium` / `High`):**
   - Evaluate **only** on Kancheepuram + Tiruvallur (where all 3 classes exist consistently), *or* log pooled 3-class strictly as a diagnostic comparison so you can see the confounding effect firsthand!
3. **Future API Output Alignment:**
   - Note clearly in FastAPI schemas whether the deployed ML model returns binary susceptibility (`Low` / `High` with an `"elevated"` uncertainty band near probability ~0.5 if warranted — **not** pretending it learned a true `Medium` class from GCC!) combined cleanly with the 3-tier `Low / Medium / High` rainfall severity layer.
