# FloodGuard ML — Stage 3: Model Training, Spatial Validation & Evaluation Report

> **Status:** Complete. Best objectively selected **Set A (strictly pre-event)** model saved in `models/` and ready for Stage 4 FastAPI integration.
> **Important Disclaimer:** All predicted scores reflect **relative historical flood severity (`Low` vs `High`) among reported flood hotspots** — **NOT** calibrated real-world probabilities of flooding, and **NOT** safety assurances for unrecorded streets.

---

## 1. Learning Guide: What We Tested and Why

- **Target variable:**
  - `primary_binary` (`n = 530` clean non-conflicting rows, `138` spatial blocks): `Low (270)` vs `High (260)`, `Medium` excluded.
  - `gcc_control_binary` (`n = 326` rows, `50` blocks): GCC-only single-agency control (`202 Low` vs `124 High`, uniform `<2 ft` vs `≥3 ft` definitions).
  - `suburbs_3class_diag` (`n = 307` clean rows, `157` blocks): Kancheepuram + Tiruvallur 3-class diagnostic (`Low`, `Medium`, `High`).
- **Validation strategy — Nested 5×3 Spatial `StratifiedGroupKFold`:**
  - Grouped by `spatial_block_3km` (3 km × 3 km grid cells) so **zero neighboring streets leak between training and testing folds**.
  - `SimpleImputer(strategy="median")` and `StandardScaler()` are fit **only inside each training fold** via `sklearn.pipeline.Pipeline`.
  - Inner 3-fold `StratifiedGroupKFold` performs fair, lightweight hyperparameter tuning inside each outer fold for **every** algorithm (not just XGBoost!).
- **Why each algorithm was tested:**
  - **DummyBaseline (Stratified):** Random-chance sanity check. Any real model must clearly beat it.
  - **Logistic Regression:** Simple, regularized linear model — strong baseline on small datasets (`<1,000` rows) and resistant to overfitting.
  - **Random Forest:** Bagged decision trees — captures non-linear thresholds and spatial interactions without heavy tuning.
  - **XGBoost:** Gradient-boosted trees — often excels on larger tabular datasets, tested with conservative shallow trees (`max_depth` 2–4, `reg_lambda=2.0`) to avoid overfitting `300–530` rows.

---

## 2. Complete Out-of-Fold Results (5-Fold Spatial `GroupKFold`)

> Binary metrics report **High class** Precision / Recall / F1. Multiclass (`suburbs_3class_diag`) reports **macro avg**.
> `Set_A_pre_event` (15 features) uses **only 2005 historical data + coordinates**. `Set_B_plus_2015_ext_DIAG` (20 features) adds same-event 2015 NRSC extent strictly as a **diagnostic ablation** (never deployed).

| Task | Feature Set | Model | Accuracy | Precision | Recall | F1 | **PR-AUC** | ROC-AUC |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `primary_binary` (n=530) | **Set A (pre-event)** | DummyBaseline | 0.5208 | 0.5116 | 0.5077 | 0.5097 | 0.5013 | 0.5205 |
| `primary_binary` (n=530) | **Set A (pre-event)** | **LogisticRegression** ★ | **0.5849** | **0.5813** | 0.5500 | 0.5652 | **0.6611** | **0.6375** |
| `primary_binary` (n=530) | **Set A (pre-event)** | RandomForest | 0.5509 | 0.5404 | 0.5654 | 0.5526 | 0.5964 | 0.6055 |
| `primary_binary` (n=530) | **Set A (pre-event)** | XGBoost | 0.5755 | 0.5632 | **0.6000** | **0.5810** | 0.5501 | 0.5920 |
| `primary_binary` (n=530) | Set B (+2015, DIAG) | LogisticRegression | 0.5943 | 0.5896 | 0.5692 | 0.5793 | 0.6398 | 0.6386 |
| `primary_binary` (n=530) | Set B (+2015, DIAG) | RandomForest | 0.5604 | 0.5474 | 0.6000 | 0.5725 | 0.5837 | 0.6014 |
| `primary_binary` (n=530) | Set B (+2015, DIAG) | XGBoost | 0.5547 | 0.5444 | 0.5654 | 0.5547 | 0.5519 | 0.5754 |
| `gcc_control_binary` (n=326) | **Set A (pre-event)** | DummyBaseline | 0.4939 | 0.3186 | 0.2903 | 0.3038 | 0.3624 | 0.4546 |
| `gcc_control_binary` (n=326) | **Set A (pre-event)** | LogisticRegression | 0.5767 | 0.4478 | 0.4839 | 0.4651 | 0.5126 | 0.5943 |
| `gcc_control_binary` (n=326) | **Set A (pre-event)** | RandomForest | 0.6196 | 0.5000 | **0.6129** | 0.5507 | 0.5247 | **0.6514** |
| `gcc_control_binary` (n=326) | **Set A (pre-event)** | **XGBoost** | **0.6350** | **0.5170** | **0.6129** | **0.5609** | **0.5568** | 0.6301 |
| `gcc_control_binary` (n=326) | Set B (+2015, DIAG) | LogisticRegression | 0.6227 | 0.5036 | 0.5565 | 0.5287 | 0.5304 | 0.6484 |
| `gcc_control_binary` (n=326) | Set B (+2015, DIAG) | RandomForest | 0.6472 | 0.5378 | 0.5161 | 0.5267 | 0.5502 | 0.6559 |
| `gcc_control_binary` (n=326) | Set B (+2015, DIAG) | XGBoost | 0.6196 | 0.5000 | 0.5645 | 0.5303 | 0.5829 | 0.6644 |
| `suburbs_3class_diag` (n=307) | **Set A (pre-event)** | DummyBaseline | 0.3974 | 0.3608 | 0.3607 | 0.3600 | 0.3455 | 0.5225 |
| `suburbs_3class_diag` (n=307) | **Set A (pre-event)** | LogisticRegression | 0.4332 | 0.4228 | **0.4327** | 0.4235 | 0.4559 | **0.6195** |
| `suburbs_3class_diag` (n=307) | **Set A (pre-event)** | RandomForest | **0.4463** | **0.4256** | 0.4257 | **0.4255** | **0.4602** | 0.5953 |
| `suburbs_3class_diag` (n=307) | **Set A (pre-event)** | XGBoost | **0.4463** | 0.4136 | 0.4031 | 0.4021 | 0.4424 | 0.5850 |
| `suburbs_3class_diag` (n=307) | Set B (+2015, DIAG) | LogisticRegression | 0.4235 | 0.4146 | 0.4210 | 0.4151 | 0.4956 | 0.6264 |
| `suburbs_3class_diag` (n=307) | Set B (+2015, DIAG) | RandomForest | 0.4528 | 0.4326 | 0.4331 | 0.4326 | 0.4737 | 0.6076 |
| `suburbs_3class_diag` (n=307) | Set B (+2015, DIAG) | XGBoost | 0.4137 | 0.3873 | 0.3826 | 0.3830 | 0.4394 | 0.5833 |

---

## 3. Honest Interpretation — Three Crucial Takeaways

### 1. Why `LogisticRegression` won (and why XGBoost was NOT picked automatically)
- On `primary_binary` `Set_A_pre_event`, **LogisticRegression** achieved the highest **PR-AUC (`0.6611`)**, **ROC-AUC (`0.6375`)**, **Accuracy (`0.5849`)**, and **Precision (`0.5813`)**.
- **XGBoost** achieved higher **Recall (`0.6000`)** and **F1 (`0.5810`)** at the default `0.50` threshold, *but* markedly lower **PR-AUC (`0.5501`)** and **ROC-AUC (`0.5920`)**, indicating noisier probability ranking across unseen spatial blocks on this small dataset.
- Following the objective pre-registered criterion (highest out-of-fold PR-AUC on `primary_binary Set_A_pre_event`), **`LogisticRegression` (`C=5.0`)** was saved.

### 2. What the GCC-Only Control Revealed (Critical Bias Check!)
- **Inside GCC alone (`n = 326`, uniform `<2 ft` vs `≥3 ft` labels):**
  - `LogisticRegression` dropped sharply from **PR-AUC `0.6611 → 0.5126`** (barely better than random baseline!).
  - **`XGBoost` led GCC-only** (`PR-AUC 0.5568`, `F1 0.5609`, `Recall 0.6129`, `Accuracy 0.6350`) and `RandomForest` matched Recall (`0.6129`) with higher ROC-AUC (`0.6514`).
- **Why?** Inspecting the saved `LogisticRegression` coefficients confirms it directly:
  - **`hotspot_2005_within_5km = -1.0400`** (strongly pushes **core GCC Chennai** locations toward `Low` and **suburban Kancheepuram/Tiruvallur** locations toward `High`, mirroring the real baseline shift: GCC is `61.8% Low / 37.9% High`, whereas suburbs excluding Medium are `32.7% Low / 67.3% High`!).
  - **Multicollinearity note:** `flood_2005_area_1000m_pct (-1.31)` and `flood_2005_area_2000m_pct (+1.17)` show opposite signs because nested buffers (`500 m ⊂ 1 km ⊂ 2 km`) are strongly correlated, and `latitude`/`y_km` and `longitude`/`x_km` carry identical duplicate weights.
- **Takeaway for production:** Treat the Stage 3 model as a **validated MVP pipeline with honest modest skill (~58–64% accuracy / 0.56–0.66 PR-AUC)**, NOT a finished real-world flood warning system. Adding **elevation (SRTM DEM), slope, waterways/drains, and land-use** is the single highest-impact upgrade.

### 3. Feature Ablation (`Set A` vs. `Set B`) & `suburbs_3class_diag`
- Adding same-event 2015 NRSC flood extent (`Set B`) did **not** meaningfully boost `primary_binary` PR-AUC (`0.661 → 0.640` LogReg, `0.596 → 0.584` RF, `0.550 → 0.552` XGB) and gave only a small lift on `gcc_control_binary` (`+0.018` to `+0.026` PR-AUC). This confirms **Set A (strictly pre-event)** is the right choice.
- **`suburbs_3class_diag`** achieved only **`0.4255` macro F1** (`0.4463` accuracy vs `0.3974` random baseline) — confirming that 3-class prediction is **not reliable** with the current features.

### 4. NEM 2020 Future Temporal Sanity Check (Presence-Only)
- Scored all **53 reserved NEM 2020 hotspots** (5 years after 2015) with the saved `LogisticRegression (Set A)` model:
  - **37 / 53 (`69.8%`) predicted `High`** (median score **`0.606`**, mean **`0.584`**).
  - *(Presence-only check — no true Low/High labels exist for 2020, so this is NOT accuracy.)*

---

## 4. Saved Artifacts & Visual Reports

- **Model artifacts (`models/`):**
  - [best_model_pipeline.joblib](file:///Users/mohammeddhariqib/Flood_Guard_Model/models/best_model_pipeline.joblib) — full `Pipeline(SimpleImputer → StandardScaler → LogisticRegression)`
  - [feature_columns.json](file:///Users/mohammeddhariqib/Flood_Guard_Model/models/feature_columns.json) — exact 15 `Set_A_pre_event` feature columns in order
  - [model_metadata.json](file:///Users/mohammeddhariqib/Flood_Guard_Model/models/model_metadata.json) — hyperparameters, validation strategy, warnings, and NEM 2020 check
  - [evaluation_metrics.json](file:///Users/mohammeddhariqib/Flood_Guard_Model/models/evaluation_metrics.json) — complete nested-CV metrics and confusion matrices
- **Visualizations & reports (`reports/`):**
  - [model_comparison_pr_auc.png](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/model_comparison_pr_auc.png)
  - [confusion_matrices_primary.png](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/confusion_matrices_primary.png)
  - [confusion_matrices_diagnostics.png](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/confusion_matrices_diagnostics.png)
  - [pr_curves_primary_set_a.png](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/pr_curves_primary_set_a.png)
  - [feature_importance_winner.png](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/feature_importance_winner.png)
  - [model_comparison.csv](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/model_comparison.csv) & [classification_reports.txt](file:///Users/mohammeddhariqib/Flood_Guard_Model/reports/classification_reports.txt)
- **FastAPI-ready inference module:**
  - [predict.py](file:///Users/mohammeddhariqib/Flood_Guard_Model/src/predict.py) — tested on Saidapet (`13.0213, 80.2231`, `75 mm/24h` rain) → `High` susceptibility (`0.8274` uncalibrated score) + `High` rainfall severity (`Heavy Rain`) → `High` overall risk.

---

## 5. How to Re-run Stage 3

```bash
.venv/bin/python3 src/train.py
.venv/bin/python3 src/evaluate.py
.venv/bin/python3 src/predict.py
```
