# FloodGuard ML — Stage 1: Dataset Feasibility Report

> **Purpose:** Validate all 15 uploaded datasets *before* building any preprocessing pipeline or training a model, verify what can and cannot be joined in space and time, and determine whether a scientifically valid target variable exists for supervised flood-risk prediction in Chennai.

---

## 1. Executive Summary

- **Total uploaded files inspected:** 15 (12 `.parquet`, 3 `.csv`), totaling ~6.5 MB.
- **No fabricated labels:** You **cannot** directly train a dynamic "daily rain → flood / no-flood" classifier from the uploaded files alone, because **there is no multi-year, day-by-day ground-truth flood log** matching the rainfall datasets.
- **Why:**
  - The crowdsourced flood report file (`reports_scrubbed.parquet`) has only **170 Chennai points**, **161 of which are `level = 1` ("No water stagnation")**, **165 of which fall in a single month (Nov 2025)**, and only **1 confirmed severe flood point (`level = 6`)**.
  - All other flood datasets (`hotspots_*`, `nrsc_flood_extent_2015`, `irs_flood_extent_2005`) are **static historical snapshots** of *where* flooding happened during major events (2005, 2015, NEM 2020) — not daily time series of "flooded vs. not flooded" on every calendar day.
- **What *IS* feasible right now:**
  1. **Option A (Recommended with current data): Static Spatial Flood Vulnerability / Susceptibility Model** — Predict a location's historical flood vulnerability class (`Low` / `Medium` / `High` or `Low` / `High`) using static flood hotspot records (`hotspots_gcc_2015`, `hotspots_kancheepuram_2015`, `hotspots_tiruvallur_2015`, `hotspots_irs_2005`) combined with spatial features derived from historical flood extent polygons (`nrsc_flood_extent_2015`, `irs_flood_extent_2005`) and optional nearest-station/grid rainfall statistics (like extreme historical rainfall). *(Honest caveat: with only coordinates + zone/ward + flood-extent proximity, this gives a **location susceptibility score**, not a real-time weather alert — adding DEM elevation, slope, distance to water bodies/drains, and land-use would make it much stronger.)*
  2. **Option B: Rainfall Severity + Historical Susceptibility Risk System (Two-Component / Hybrid)** — Train a valid ML model for **location susceptibility** (Option A) AND combine it separately with a transparent **rainfall hazard layer** derived from `gcc_rain_gauge_panel` / `srg_rain` / `POWER_Point_Daily` (e.g., rolling 24h/72h cumulative rainfall compared against historical Chennai extremes like 2015 and Dec 2023 Cyclone Michaung). Do **not** pretend rainfall thresholds are ground-truth flood labels; clearly label the rainfall side as a rule/percentile-based hazard index.
  3. **Option C: Obtain True Event-Date Flood Labels Before Training a Dynamic Classifier** — Source dated, geo-referenced flood/waterlogging logs (e.g., GCC complaint/helpline logs, media/news-verified flood dates across multiple monsoons, or SAR satellite inundation maps across multiple dates) so rainfall features can actually be paired with real "flooded vs. not flooded" dates.

---

## 2. Verified Dataset Inventory

### A. Rainfall & Weather Time Series (5 files)

| File | Rows × Cols | Size | Temporal Coverage | Spatial Coverage | Key Issues / Notes |
| --- | --- | --- | --- | --- | --- |
| `gcc_rain_gauge_panel.parquet` | 34,050 × 16 | 80.9 KB | `2020-11-03` → `2023-12-12` (1,135 continuous days) | 30 GCC ARG stations across 15 Chennai zones | **47.1% nulls** in `rainfall_mm`, **49.5% nulls** in `rainfall_24h_mm` (100% null in 2020; improves to 9.2% / 14.0% null in 2023). Uses `-1` sentinel in raw `rainfall`/`rainfall24` cols (exact match to NaN). `rainfall_prev_mm` is 100% null; `previous_rainfall` is always `-1`. No lat/lon columns inside this file. First non-null reading starts `2021-08-13`. Peaks at **639.0 mm** (24h) on `2023-12-04` (Cyclone Michaung). |
| `srg_rain.parquet` | 662,904 × 8 | 4.46 MB | `1975-12-31` → `2026-02-17` (42 years present; **missing 1977–1983, 1986, 2020, 2022**) | 111 unique `srgid` labels (~40–53 stations/yr) | Station IDs have **inconsistent naming** across eras (e.g., `Chennai - Nungambakkam`, `Chennai_Nungambakkam`, `SRG_Chennai Nungambakkam`). **No lat/lon columns.** `object_srg` (6 non-null) and `par_id` (14 non-null) are ~100% empty. `date` strings have trailing `Z` (`2021-05-11Z`). **7 duplicate `(srgid, date)` pairs** on `2021-08-12Z` (different measurement hours `5.0` vs `6.0`). Captures extreme 2015 flood rain (Tambaram **494.2 mm**, Chembarambakkam **475.0 mm** on `2015-12-01`). Only 20 rows in 2021, 0 in 2020/2022. |
| `POWER_Point_Daily_20201101_20231231_013d08N_080d27E_UTC.csv` | 1,156 × 3 | 17.0 KB | `2020-11-01` → `2023-12-31` (continuous daily) | Single coarse grid point (`13.0827°N, 80.2707°E`, 0.5° × 0.625° MERRA-2 cell) | Very clean: 0 nulls, 0 duplicates, 0 `-999` sentinels. 9 metadata header lines must be skipped. Only 1 column (`PRECTOTCORR`, max **141.1 mm** on `2023-12-04`) — note how satellite/reanalysis smooths out peak station rainfall (141 mm vs 639 mm gauge!). |
| `tn_rain_stations.parquet` & `tn_rain_stations.csv` | 564 × 10 (each) | 41.7 KB / 62.4 KB | Single snapshot (`2023-12-25 06:16` → `08:59`) | All of Tamil Nadu (**only 11 Chennai stations**) | **CSV and Parquet are identical** (same shape, station IDs, and rainfall values). 0 nulls, 0 duplicates. All 564 stations have `status='Working'`. Only a single point-in-time snapshot (`rainfall_recorded_mm` median 0.0, max 26.4), **not a time series** — mainly useful as a **station metadata / coordinate lookup**. |
| `rainfall_statewise_daily_imd.csv` | 4,801 × 21 | 821.7 KB | `2026-08-19` → `2026-12-18` (plus 1 stray `2022-05-31` row for Daman & Diu) | 41 state/UT/region aggregates (**Tamil Nadu = 120 rows**, state-level only) | Messy CSV formatting: embedded newlines (`\n`) and `\r` in headers/values, column typos (`Cumulative Departue Per`, `Monthly Acutual`). **State-level only — too coarse for Chennai ward/location prediction**, and zero temporal overlap with 2005/2015/2020–2023 datasets. |

### B. Crowdsourced Flood / Waterlogging Reports (1 file)

| File | Rows × Cols | Size | Temporal Coverage | Spatial Coverage | Key Issues / Notes |
| --- | --- | --- | --- | --- | --- |
| `reports_scrubbed.parquet` | 173 × 7 | 20.2 KB | `2022-11-14` → `2025-12-04` (**165/170 Chennai rows are in Nov 2025 alone**) | EPSG:4326 Points; **3 rows are in Bengaluru** (`~77.72°E, 12.98°N`) | **Cannot serve as a supervised ML target by itself.** Of 170 Chennai rows: **161 are `level=1`** (mostly `"No water stagnation"`), **8 are `level=2`** (including `"test case"`, `"No water - Walajaha Road"`, `"k hu\nk"`, `"3cm"`, `"Low"`, `"Below Ankle deep"`), and only **1 is `level=6`** (`2025-12-04`, Manali/Puzhal outflow). Extreme class imbalance and noisy text. |

### C. Historical Flood Hotspots — Point GeoParquet (6 files, all EPSG:4326)

| File | Rows × Cols | Size | Event / Period | Target / Severity Column | Class Balance & Quality Notes |
| --- | --- | --- | --- | --- | --- |
| `hotspots_gcc_2015.parquet` | 327 × 15 | 36.2 KB | 2015 Floods | `vulnerability` / `inundation_ft` (exact 1:1 mapping) | Low `<2ft`: **202**, Medium `2–3ft`: **1**, High `3–5ft`: **86**, Very High `>5ft`: **38**. Covers GCC zones 1–15, 119 wards (1 row has `ward=0`). Binary flag cols (`vhvul_ab5f`, `hvul_3to5f`, `lvul_less2`) are messy (`-`, `_`, `Nil`, `No`, `yes`, nulls); `mvul_2to3f` is 100% null. 0 coordinate duplicates. |
| `hotspots_kancheepuram_2015.parquet` | 139 × 13 | 26.6 KB | 2015 Floods | `vulnerability` | Medium: **54**, Low: **29**, Very high: **28**, High: **28** (note lowercase `'Very high'`). Includes free-text `inundation`, `source`, `escape_route`, and numeric `distance` (0–3). Covers southern metro suburbs (Tambaram, Pallavaram, Alandur, Sholinganallur, Thiruporur, Chengalpattu, Sriperumbudur). |
| `hotspots_tiruvallur_2015.parquet` | 200 × 10 | 24.4 KB | 2015 Floods | `vulnerability` | High: **73**, Medium: **61**, Low: **48**, Very High: **18**. **Data quality bug:** 8 points fall outside the Greater Chennai/Tiruvallur bbox — 4 are clearly geocoding errors (e.g., lat `9.67°N` in southern TN for Sholavaram/Ponneri, `78.56°E` for Thiruvottiyur Zone-1!). 39 repeated lat/lon pairs (161 unique points across 200 rows). |
| `hotspots_irs_2005.parquet` | 200 × 6 | 20.4 KB | 2005 Floods | `flood_depth` (continuous, 0.1–7.0, median 0.75) | 0 nulls in `flood_depth` and coords, **62.0% null in `location`** text. Units of `flood_depth` should be documented/verified (values up to 7.0 likely feet, consistent with 2015 reports, though unlabelled in schema). Geometry is `Point Z`. |
| `hotspots_gcc_nem2020.parquet` | 53 × 6 | 12.5 KB | NEM 2020 | *None* (presence-only hotspot points) | Only `id`, `name`, `slno`, `latitude`, `longitude`, `geometry`. **No severity/depth column** — presence-only (useful as a validation layer or positive flood indicator, not standalone multiclass labels). |
| `hotspots_vellore_2015.parquet` | 29 × 10 | 13.2 KB | 2015 Floods | `types` | Medium: **27**, Low: **2**. Located west of Chennai (`79.36°E–79.75°E`, Vellore/Nemili/Arakkonam/Walajapet). **Outside Chennai scope.** |

### D. Historical Flood Extent Polygons — GeoParquet (2 files, all EPSG:4326)

| File | Rows × Cols | Size | Event | Geometry & Bounds | Quality Notes |
| --- | --- | --- | --- | --- | --- |
| `nrsc_flood_extent_2015.parquet` | 4,001 × 5 | 802.6 KB | 2015 Floods | `MultiPolygon`, `(79.3466, 12.5190, 80.3191, 13.3297)` | `pixelvalue` counts: `{0: 2, 1: 3392, 13: 607}`. `area` and `perimeter` are in **degrees** (not km²/meters) — 5 rows have `area=0` and `perimeter=0`. Needs projection (e.g., UTM 44N / EPSG:32644) for accurate distance/area features. |
| `irs_flood_extent_2005.parquet` | 235 × 3 | 124.2 KB | 2005 Floods | `MultiPolygon Z`, `(80.0020, 12.8490, 80.3298, 13.2939)` | `name` contains unlabelled float strings (likely area in m²/ft²). Covers core Chennai metro cleanly. |

---

## 3. Compatibility & Joinability Analysis

### Temporal Overlap Matrix

```
2005        : [hotspots_irs_2005, irs_flood_extent_2005]  | srg_rain (present)
2015        : [hotspots_gcc_2015, hotspots_kanch_2015, hotspots_tiruv_2015, nrsc_flood_extent_2015] | srg_rain (53 stations, incl. 2015-12-01 peak)
2020        : [hotspots_gcc_nem2020] | POWER (Nov-Dec), gcc_panel (100% null!), srg_rain (MISSING)
2021-2023   : [reports_scrubbed: only 3 rows!] | gcc_panel (active Aug 2021-Dec 2023), POWER (full), srg_rain (sparse 2021, no 2022, active 2023)
2024        : [reports_scrubbed: 1 "test case" row] | srg_rain (41 stations)
2025-11..12 : [reports_scrubbed: 166 Chennai rows, mostly level=1] | srg_rain (51 stations)
2026-08..12 : [NO flood labels] | imd_statewise_daily (Tamil Nadu state-level only)
```

**Key Takeaway on Time Joins:**
- `gcc_rain_gauge_panel` (Aug 2021–Dec 2023) and `POWER_Point_Daily` (Nov 2020–Dec 2023) overlap strongly with **each other**, but have **almost zero flood ground-truth labels** during that window.
- `srg_rain` overlaps with the **2015 flood event** (`2015-12-01`) and **Nov–Dec 2025 reports**, *however* `srg_rain` has **no coordinates** in the file, and the 2025 reports are 95% "no water stagnation" (`level=1`).
- `imd_statewise_daily` (Aug–Dec 2026) overlaps with **nothing** and is state-level only.

### Spatial Overlap (Point-in-Polygon Check)

Using exact WKB containment against the two historical flood extent polygons:

| Point Dataset | Total Points | Inside `nrsc_flood_extent_2015` | Inside `irs_flood_extent_2005` |
| --- | --- | --- | --- |
| `hotspots_gcc_2015` | 327 | 105 (32.1%) | 33 (10.1%) |
| `hotspots_gcc_nem2020` | 53 | 7 (13.2%) | 28 (52.8%) |
| `hotspots_irs_2005` | 200 | 54 (27.0%) | 28 (14.0%) |
| `hotspots_kancheepuram_2015` | 139 | 8 (5.8%) | 13 (9.4%) |
| `hotspots_tiruvallur_2015` | 200 | 14 (7.0%) | 33 (16.5%) |
| `reports_scrubbed` (Chennai bbox) | 170 | 49 (28.8%) | 5 (2.9%) |

**Why only 10–53% fall strictly *inside* the polygons:** Flood hotspot points are typically road/street locations or slightly offset pins near inundated zones, and satellite flood masks miss narrow streets/urban canyons. That means **distance to nearest flood polygon** (and **flooded area within a buffer**, e.g., 250 m / 500 m / 1 km) will be far more informative than a simple yes/no inside flag.

---

## 4. Target Variable & Supervised Learning Feasibility

| Potential Target | Source | Feasible? | Why / Limitation |
| --- | --- | --- | --- |
| **Daily flood occurrence (Yes/No) from `reports_scrubbed` + rainfall** | `reports_scrubbed` + `gcc_rain_gauge_panel`/`srg_rain` | **NO** | Only 1 severe report and 8 `level=2` reports across 3 years; 161/170 are `level=1` ("No water stagnation"); clustered in Nov 2025. Training on this would be statistically meaningless / fake. |
| **Hourly / 1h, 3h, 6h rainfall lag features** | `gcc_rain_gauge_panel` / `srg_rain` / `POWER` | **NO** | Only `gcc_rain_gauge_panel` has a single 1-hour snapshot (`rainfall_mm` for `8:30–9:30 am`) plus 24h total; **no continuous hourly series** exists in any uploaded file. |
| **Water level, elevation, drainage, land-use** | Uploaded files | **NO** | Not present in any of the 15 uploaded datasets. *(Must be documented as unavailable — do NOT invent values — or fetched later from OpenStreetMap / SRTM DEM.)* |
| **Static Location Flood Vulnerability Class (`Low` / `Medium` / `High`)** | `hotspots_gcc_2015` + `hotspots_kancheepuram_2015` + `hotspots_tiruvallur_2015` (+ optional `hotspots_irs_2005` depth) | **YES (with clear caveats)** | **~666 Chennai/metro hotspot rows** (after removing 8 bad Tiruvallur coords, keeping `Low` / `Medium` / `High` / `Very High`; note `gcc_2015` alone has only 1 `Medium` row!). Combining `gcc_2015` + `kancheepuram_2015` + `tiruvallur_2015` gives balanced enough classes if mapped carefully (e.g., `Low` = Low, `Medium` = Medium, `High` = High + Very High). **Critical caveat:** We must avoid **data leakage** — do NOT use `inundation_ft`, `inundation_level`, or `vhvul_ab5f`/`hvul_3to5f`/`lvul_less2` as input features, because they directly encode the target! |

---

## 5. Is XGBoost Suitable Here?

- **For tabular spatial susceptibility modeling (small dataset, ~600–850 rows):** XGBoost works well for non-linear geographic boundaries and feature interactions (e.g., coordinates × distance to 2005/2015 flood extents × zone density), **but** on small datasets (<1,000 rows), simpler models like **Logistic Regression** and **Random Forest** can easily match or beat XGBoost and generalize better without overfitting. That is why comparing Logistic Regression, Random Forest, and XGBoost with a **spatial (group/block) cross-validation split** is essential.
- **Avoid spatial leakage:** If we randomly split nearby streets in the same ward/locality into train and test sets, every model will memorize coordinates and report artificially high accuracy (e.g., 95%+) without generalizing to unseen areas. We should use **spatial/zone-aware splitting**.

---

## 6. Recommended Next Step (Decision Needed Before Stage 2)

Before writing preprocessing or training code, please confirm **which project framing** you want to build:

1. **Option 1 — Hybrid FloodGuard (Recommended with current data):**
   - **ML model (XGBoost vs. RF vs. Logistic Regression):** Predict **static location flood vulnerability (`Low` / `Medium` / `High`)** using the harmonized 2015 Chennai Metro hotspot dataset (`hotspots_gcc_2015` + `hotspots_kancheepuram_2015` + clean `hotspots_tiruvallur_2015`, ~658 rows) engineered with **spatial features** from `nrsc_flood_extent_2015`, `irs_flood_extent_2005`, `hotspots_irs_2005` (historical depth nearby), and `hotspots_gcc_nem2020` (wait — careful if used for validation instead of features!).
   - **Transparent rainfall hazard layer (separate, non-ML or percentile-based):** Summarize historical Chennai rainfall extremes from `gcc_rain_gauge_panel` / `POWER_Point_Daily` / `srg_rain` so the FastAPI app can accept *both* location and current/forecast 24h rainfall and return location susceptibility + rainfall severity + combined advisory (clearly documenting that the rainfall adjustment is rule-based, not a trained joint probability).
2. **Option 2 — Pure Static Flood Susceptibility ML Model only** (same ML target, no rainfall rule layer in the API yet).
3. **Option 3 — Pause to enrich features/labels first** (e.g., download Chennai elevation/DEM, waterways/drainage from OpenStreetMap, or additional dated flood records before training).
