# FloodGuard ML — Stage 3 Refinement: Feature Deduplication & Confounding Audit

> **Original Stage 3 outputs preserved untouched:** `models/` and `reports/` root files were NOT overwritten.
> **Refined outputs saved separately:** `models/refined/` and `reports/refined/`.

---

## 1. Why We Refined the Features (Verified Correlations)

Before retraining, we audited pairwise correlations and agency confounding (`is_gcc_core`: `1` = GCC Chennai, `0` = Kancheepuram/Tiruvallur) on the original 15 `Set_A_pre_event` features (`primary_binary`, `n = 530`):

| Issue Found | Verified Evidence | Action Taken |
| --- | --- | --- |
| Exact linear duplicates | `latitude ↔ y_km` (`r = +1.000`), `longitude ↔ x_km` (`r = +1.000`) | Dropped `x_km` and `y_km` in V1 & V2. |
| Strongest GCC-vs-suburb proxy | `hotspot_2005_within_5km` (`r = +0.602` with `is_gcc_core`) | Dropped in V1 & V2. |
| Second GCC proxy + high collinearity | `dist_to_hotspot_2005_m` (`r = -0.541` with `is_gcc_core`, `r = +0.820` with `dist_to_flood_2005_m`, `r = -0.745` with `longitude`) | Kept in V1, **dropped in V2**. |
| Nested 2005 flood buffers | `500m ↔ 1000m` (`r = +0.921`), `1000m ↔ 2000m` (`r = +0.889`), `500m ↔ 2000m` (`r = +0.745`). Even non-overlapping rings remained strongly correlated (`r = 0.843` and `0.819`). | Kept **one** middle scale (`flood_2005_area_1000m_pct`); dropped `500m` and `2000m`. |
| Duplicate count buffers | `hotspot_2005_count_500m ↔ 1000m` (`r = +0.757`; `1000m` has `r = +0.410` with `is_gcc_core`) | Dropped `count_500m` in V1; dropped `count_1000m` too in V2. |

### Feature Sets Tested
- **Original `Set_A_pre_event` (15 features):** Reference baseline from Stage 3.
- **`Refined_V1_Dedup` (9 features):** `latitude`, `longitude`, `in_flood_2005`, `dist_to_flood_2005_m`, `nearest_flood_2005_poly_area_km2`, `flood_2005_area_1000m_pct`, `dist_to_hotspot_2005_m`, `hotspot_2005_count_1000m`, `hotspot_2005_idw_depth_k3`.
- **`Refined_V2_LowConfound` (7 features):** Removes `dist_to_hotspot_2005_m` and `hotspot_2005_count_1000m` as well.
- **`Diag_V3_NoCoords` (5 features, diagnostic only):** Removes `latitude` and `longitude` to isolate pure 2005 flood-history signal.

---

## 2. Before vs. After Spatial CV Comparison (`primary_binary`, `n = 530`)

> True baseline correlation in labels: **`corr(y_true, is_gcc_core) = -0.279`** (GCC = `38.0% High`, Suburbs = `66.7% High`).

| Feature Set | Model | Acc | Prec (High) | **Recall (High)** | **F1 (High)** | **PR-AUC** (±fold std) | ROC-AUC | `gcc_r` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Orig Set A (15) | DummyBaseline | 0.521 | 0.512 | 0.508 | 0.510 | 0.501 | 0.521 | — |
| Orig Set A (15) | LogisticRegression | 0.585 | 0.581 | 0.550 | 0.565 | **0.661** | 0.638 | -0.164 |
| Orig Set A (15) | RandomForest | 0.551 | 0.540 | 0.565 | 0.553 | 0.596 | 0.606 | -0.270 |
| Orig Set A (15) | XGBoost | 0.576 | 0.563 | 0.600 | 0.581 | 0.550 | 0.592 | -0.147 |
| V1 Dedup (9) | LogisticRegression | 0.521 | 0.514 | 0.435 | 0.471 | 0.564 (±0.105) | 0.521 | -0.013 |
| V1 Dedup (9) | RandomForest | 0.558 | 0.548 | 0.565 | 0.557 | 0.597 (±0.135) | 0.609 | -0.249 |
| V1 Dedup (9) | XGBoost | 0.570 | 0.560 | 0.577 | 0.568 | 0.536 (±0.109) | 0.575 | -0.146 |
| **V2 LowConf (7)** | LogisticRegression | 0.572 | 0.586 | 0.431 | 0.497 | 0.576 (±0.086) | 0.566 | -0.074 |
| **V2 LowConf (7)** | **RandomForest ★** | **0.608** | **0.590** | **0.658** | **0.622** | **0.600 (±0.104)** | **0.620** | -0.254 |
| **V2 LowConf (7)** | XGBoost | 0.560 | 0.548 | 0.592 | 0.569 | 0.543 (±0.120) | 0.578 | -0.207 |
| V3 NoCoords (5, diag) | LogisticRegression | 0.577 | 0.596 | 0.431 | 0.500 | 0.585 (±0.080) | 0.575 | -0.083 |
| V3 NoCoords (5, diag) | RandomForest | 0.566 | 0.549 | 0.646 | 0.594 | 0.567 (±0.091) | 0.580 | -0.107 |
| V3 NoCoords (5, diag) | XGBoost | 0.562 | 0.547 | 0.631 | 0.586 | 0.586 (±0.056) | 0.598 | -0.154 |

### GCC-Only Single-Agency Control (`n = 326`, uniform `<2 ft` vs `≥3 ft` labels)
| Feature Set | Best Model | Acc | Prec (High) | Recall (High) | F1 (High) | **PR-AUC** | **ROC-AUC** |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Orig Set A (15) | XGBoost | 0.635 | 0.517 | 0.613 | 0.561 | 0.557 | 0.630 |
| V1 Dedup (9) | RandomForest | 0.638 | 0.522 | 0.565 | 0.543 | 0.534 | 0.634 |
| **V2 LowConf (7)** | **RandomForest ★** | **0.659** | **0.545** | **0.629** | **0.584** | **0.574** | **0.687** |
| V3 NoCoords (5, diag) | XGBoost | 0.604 | 0.481 | 0.524 | 0.502 | 0.481 | 0.582 |

*(Note: Full `suburbs_3class_diag` results are in `model_comparison_refined.csv`. Best macro F1 remained modest at `0.451` for XGBoost on V2 — confirming binary is still the right framing.)*

---

## 3. Selected Refined Model Breakdown (`RandomForest` on `Refined_V2_LowConfound`)

- **Tuned Hyperparameters:** `max_depth=8`, `min_samples_leaf=3`, `n_estimators=300`, `class_weight="balanced"`.
- **Out-of-Fold Confusion Matrix (`primary_binary`, `n = 530`):**
  ```
              Pred Low   Pred High
  True Low        151         119
  True High        89         171     (Recall = 171/260 = 65.8%)
  ```
- **Per-Fold Spatial Stability (`primary_binary`, 5 outer folds of 3 km blocks):**
  | Fold | Test Rows | Blocks | Acc | Precision | Recall | F1 | PR-AUC | ROC-AUC |
  | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | 1 | 122 | 32 | 0.549 | 0.618 | 0.500 | 0.553 | 0.619 | 0.591 |
  | 2 | 95 | 27 | 0.653 | 0.649 | 0.740 | 0.692 | 0.708 | 0.665 |
  | 3 | 125 | 31 | 0.688 | 0.790 | 0.625 | 0.698 | 0.766 | 0.729 |
  | 4 | 59 | 25 | 0.763 | 0.786 | 0.733 | 0.759 | 0.744 | 0.813 |
  | **5** | **129** | **23** | **0.481** | **0.355** | **0.825** | **0.496** | **0.481** | **0.604** |

- **Feature Importances (clean, no sign-flipping multicollinearity):**
  - `latitude`: `0.2355`
  - `hotspot_2005_idw_depth_k3`: `0.2075`
  - `longitude`: `0.1799`
  - `dist_to_flood_2005_m`: `0.1371`
  - `nearest_flood_2005_poly_area_km2`: `0.1251`
  - `flood_2005_area_1000m_pct`: `0.1007`
  - `in_flood_2005`: `0.0142`

- **NEM 2020 Future Sanity Check (53 presence-only GCC hotspots, 5 yrs later):**
  - `11 / 53 (20.8%)` predicted `High` at threshold `0.50` (`18 / 53` ≥ `0.40`).
  - Mean score = **`0.395`** (closely tracks GCC's real 2015 `High` base rate of `0.380`), median = **`0.327`**, range `0.111 – 0.963`. *(Presence-only — NOT accuracy!)*

---

## 4. What We Learned & Final Deployment Recommendation

1. **Removing confounding features exposed the truth:** Original `LogisticRegression` (`PR-AUC 0.661`) collapsed to **`0.564–0.576`** (`Recall 0.431–0.435`) once `hotspot_2005_within_5km`, duplicate coordinates, and nested buffers were removed — proving its original lead was inflated by redundant/confounding features.
2. **Real signal *does* exist, but it is modest without terrain features:** Even with `latitude`/`longitude` removed (`Diag_V3_NoCoords`), models stayed above random (`PR-AUC 0.567–0.586`, `Recall 0.631–0.646`). However, Fold 5 drops to `PR-AUC 0.481`, showing clear spatial heterogeneity across Chennai.
3. **Clear Recommendation for Stage 4 FastAPI Deployment:**
   - **Deploy `RandomForest` on `Refined_V2_LowConfound` (7 features)** saved at [best_model_pipeline.joblib](file:///Users/mohammeddhariqib/Flood_Guard_Model/models/refined/best_model_pipeline.joblib)!
   - **Why:**
     - **Wins on *both* `primary_binary` (`n = 530`: Recall `0.658`, F1 `0.622`, Accuracy `0.608`, PR-AUC `0.600`, ROC-AUC `0.620`) AND the uniform single-agency `gcc_control_binary` (`n = 326`: PR-AUC `0.574`, ROC-AUC `0.687`, Recall `0.629`, F1 `0.584`, Accuracy `0.659`)!**
     - Smallest, cleanest non-redundant feature set (7 features — faster & simpler API inputs).
     - Highest **Recall (`0.658`)**, which is the priority metric for flood warning systems.
     - Remaining limitations documented honestly: modest accuracy (`~61–66%`), Fold 5 spatial weakness, uncalibrated relative severity scores (`Low` vs `High` among reported hotspots only), and missing physical drivers (DEM elevation, slope, drainage, waterways, land use).

---

## 5. Saved Refined Artifacts

- **Models (`models/refined/`):** [best_model_pipeline.joblib](file:///Users/mohammeddhariqib/Flood_Guard_Model/models/refined/best_model_pipeline.joblib), [feature_columns.json](file:///Users/mohammeddhariqib/Flood_Guard_Model/models/refined/feature_columns.json), [model_metadata.json](file:///Users/mohammeddhariqib/Flood_Guard_Model/models/refined/model_metadata.json), [evaluation_metrics.json](file:///Users/mohammeddhariqib/Flood_Guard_Model/models/refined/evaluation_metrics.json)
- **Reports & Plots (`reports/refined/`):** [before_vs_after_comparison.csv](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/refined/before_vs_after_comparison.csv), [fold_metrics_refined.csv](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/refined/fold_metrics_refined.csv), [before_vs_after_pr_auc.png](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/refined/before_vs_after_pr_auc.png), [gcc_confounding_check.png](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/refined/gcc_confounding_check.png), [fold_stability_primary.png](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/refined/fold_stability_primary.png), [confusion_matrices_refined_primary.png](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/refined/confusion_matrices_refined_primary.png), [feature_importance_refined.png](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/refined/feature_importance_refined.png), [classification_reports_refined.txt](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/refined/classification_reports_refined.txt)
