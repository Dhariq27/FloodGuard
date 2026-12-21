"""Stage 3 Refinement: Deduplicated & Low-Confounding Feature Retraining.

Preserves ALL original Stage 3 outputs untouched (models/, reports/).
Saves ALL refined outputs separately under:
  - models/refined/
  - reports/refined/

Tests three principled feature refinements against the original 15-feature
Set_A_pre_event baseline using the EXACT SAME 5x3 nested StratifiedGroupKFold
splits (spatial_block_3km, random_state=42):

  - Refined_V1_Dedup (9 feats):
      Drops x_km, y_km (r=1.000 duplicates), hotspot_2005_within_5km
      (r=+0.602 GCC proxy), flood_2005_area_500m_pct & 2000m_pct (r=0.89-0.92
      nested buffers), hotspot_2005_count_500m (r=0.76 with count_1000m).
  - Refined_V2_LowConfound (7 feats):
      Also drops dist_to_hotspot_2005_m (r=-0.541 GCC proxy, r=+0.820 with
      dist_to_flood_2005_m) and hotspot_2005_count_1000m (r=+0.410 GCC proxy).
  - Diag_V3_NoCoords (5 feats):
      Diagnostic ONLY — removes latitude & longitude too, isolating how much
      signal comes purely from 2005 flood-history features vs. geography.

Also computes per-fold metrics across all 5 spatial blocks and evaluates
geographic confounding directly via correlation of predicted scores with
is_gcc_core (agency indicator: 1=GCC, 0=suburbs).
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.preprocessing import label_binarize

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning)

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import train as base_train

MODELS_REF_DIR = ROOT / "models" / "refined"
REPORTS_REF_DIR = ROOT / "reports" / "refined"
ORIG_COMP_CSV = ROOT / "reports" / "model_comparison.csv"

RANDOM_STATE = 42
OUTER_SPLITS = 5
INNER_SPLITS = 3

REFINED_FEATURE_SETS: Dict[str, List[str]] = {
    "Refined_V1_Dedup": [
        "latitude",
        "longitude",
        "in_flood_2005",
        "dist_to_flood_2005_m",
        "nearest_flood_2005_poly_area_km2",
        "flood_2005_area_1000m_pct",
        "dist_to_hotspot_2005_m",
        "hotspot_2005_count_1000m",
        "hotspot_2005_idw_depth_k3",
    ],
    "Refined_V2_LowConfound": [
        "latitude",
        "longitude",
        "in_flood_2005",
        "dist_to_flood_2005_m",
        "nearest_flood_2005_poly_area_km2",
        "flood_2005_area_1000m_pct",
        "hotspot_2005_idw_depth_k3",
    ],
    "Diag_V3_NoCoords": [
        "in_flood_2005",
        "dist_to_flood_2005_m",
        "nearest_flood_2005_poly_area_km2",
        "flood_2005_area_1000m_pct",
        "hotspot_2005_idw_depth_k3",
    ],
}


def compute_fold_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_proba: np.ndarray,
    is_binary: bool,
    n_classes: int,
) -> Dict[str, float]:
    acc = accuracy_score(y_true, y_pred)
    if is_binary:
        prec = precision_score(y_true, y_pred, pos_label=1, zero_division=0)
        rec = recall_score(y_true, y_pred, pos_label=1, zero_division=0)
        f1 = f1_score(y_true, y_pred, pos_label=1, zero_division=0)
        pr_auc = average_precision_score(y_true, y_proba[:, 1]) if len(np.unique(y_true)) == 2 else np.nan
        roc_auc = roc_auc_score(y_true, y_proba[:, 1]) if len(np.unique(y_true)) == 2 else np.nan
    else:
        prec = precision_score(y_true, y_pred, average="macro", zero_division=0)
        rec = recall_score(y_true, y_pred, average="macro", zero_division=0)
        f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)
        y_bin = label_binarize(y_true, classes=list(range(n_classes)))
        pr_auc = average_precision_score(y_bin, y_proba, average="macro")
        roc_auc = (
            roc_auc_score(y_bin, y_proba, average="macro", multi_class="ovr")
            if len(np.unique(y_true)) == n_classes
            else np.nan
        )
    return {
        "accuracy": round(float(acc), 4),
        "precision": round(float(prec), 4),
        "recall": round(float(rec), 4),
        "f1": round(float(f1), 4),
        "pr_auc": round(float(pr_auc), 4) if pd.notna(pr_auc) else np.nan,
        "roc_auc": round(float(roc_auc), 4) if pd.notna(roc_auc) else np.nan,
    }


def run_refined_cv(
    task_name: str,
    task: Dict[str, Any],
    fs_name: str,
    feature_cols: List[str],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[pd.DataFrame], Dict[str, Any]]:
    df = task["df"]
    X = df[feature_cols].copy()
    y = task["y"]
    groups = task["groups"]
    classes = task["classes"]
    is_binary = task["is_binary"]
    n_classes = len(classes)

    outer_cv = StratifiedGroupKFold(n_splits=OUTER_SPLITS, shuffle=True, random_state=RANDOM_STATE)
    splits = list(outer_cv.split(X, y, groups))

    model_names = ["DummyBaseline", "LogisticRegression", "RandomForest", "XGBoost"]
    oof_preds = {m: np.zeros(len(y), dtype=int) for m in model_names}
    oof_probs = {m: np.zeros((len(y), n_classes), dtype=float) for m in model_names}
    fold_rows: List[Dict[str, Any]] = []
    fold_params: Dict[str, List[Dict[str, Any]]] = {m: [] for m in model_names}

    for fold_idx, (tr_idx, te_idx) in enumerate(splits):
        overlap = set(groups[tr_idx]).intersection(set(groups[te_idx]))
        assert len(overlap) == 0, f"Spatial leakage detected in fold {fold_idx}"

        X_tr, y_tr, g_tr = X.iloc[tr_idx], y[tr_idx], groups[tr_idx]
        X_te, y_te = X.iloc[te_idx], y[te_idx]

        specs = base_train.make_model_specs(is_binary, y_tr)
        inner_cv = StratifiedGroupKFold(n_splits=INNER_SPLITS, shuffle=True, random_state=RANDOM_STATE + fold_idx)
        scoring = "average_precision" if is_binary else "f1_macro"

        for name, pipe, grid in specs:
            if grid:
                gs = GridSearchCV(
                    estimator=pipe,
                    param_grid=grid,
                    cv=inner_cv.split(X_tr, y_tr, g_tr),
                    scoring=scoring,
                    refit=True,
                    n_jobs=1,
                )
                gs.fit(X_tr, y_tr)
                best_est = gs.best_estimator_
                fold_params[name].append(gs.best_params_)
            else:
                pipe.fit(X_tr, y_tr)
                best_est = pipe
                fold_params[name].append({})

            pred_f = best_est.predict(X_te)
            prob_f = best_est.predict_proba(X_te)
            oof_preds[name][te_idx] = pred_f
            oof_probs[name][te_idx] = prob_f

            fm = compute_fold_metrics(y_te, pred_f, prob_f, is_binary, n_classes)
            fold_rows.append({
                "task": task_name,
                "feature_set": fs_name,
                "model": name,
                "fold": fold_idx + 1,
                "n_test_rows": int(len(te_idx)),
                "n_test_blocks": int(len(np.unique(groups[te_idx]))),
                **fm,
            })

    summary_rows: List[Dict[str, Any]] = []
    oof_dfs: List[pd.DataFrame] = []
    detailed: Dict[str, Any] = {}

    is_gcc_arr = df["is_gcc_core"].values

    for name in model_names:
        metrics = base_train.evaluate_oof(y, oof_preds[name], oof_probs[name], classes, is_binary)
        # Geographic confounding check on primary_binary: correlation between predicted
        # High score and is_gcc_core (0 = no GCC vs suburb bias; negative = pushes suburbs High!)
        gcc_corr = None
        if task_name == "primary_binary" and is_binary:
            gcc_corr = round(float(np.corrcoef(oof_probs[name][:, 1], is_gcc_arr)[0, 1]), 4)

        m_folds = [r for r in fold_rows if r["model"] == name]
        pr_std = round(float(np.nanstd([r["pr_auc"] for r in m_folds])), 4)
        f1_std = round(float(np.nanstd([r["f1"] for r in m_folds])), 4)

        summary_rows.append({
            "task": task_name,
            "feature_set": fs_name,
            "model": name,
            "n_rows": int(len(y)),
            "n_features": int(len(feature_cols)),
            "n_spatial_blocks": int(len(np.unique(groups))),
            "accuracy": metrics["accuracy"],
            "precision": metrics["precision_high_or_macro"],
            "recall": metrics["recall_high_or_macro"],
            "f1": metrics["f1_high_or_macro"],
            "pr_auc": metrics["pr_auc"],
            "roc_auc": metrics["roc_auc"],
            "fold_pr_auc_std": pr_std,
            "fold_f1_std": f1_std,
            "score_corr_with_is_gcc_core": gcc_corr,
            "metric_scope": "High class" if is_binary else "macro avg",
        })
        detailed[name] = {
            **metrics,
            "fold_pr_auc_std": pr_std,
            "fold_f1_std": f1_std,
            "score_corr_with_is_gcc_core": gcc_corr,
            "fold_best_params": fold_params[name],
        }
        oof_dfs.append(pd.DataFrame({
            "task": task_name,
            "feature_set": fs_name,
            "model": name,
            "record_id": df["record_id"].values,
            "is_gcc_core": is_gcc_arr,
            "spatial_block_3km": groups,
            "y_true": y,
            "y_pred": oof_preds[name],
            "prob_class_0": np.round(oof_probs[name][:, 0], 5),
            "prob_class_1": np.round(oof_probs[name][:, 1], 5),
            "prob_class_2": np.round(oof_probs[name][:, 2], 5) if n_classes == 3 else np.nan,
        }))

    return summary_rows, fold_rows, oof_dfs, detailed


def run_nem2020_check_refined(model_pipe: Any, feature_cols: List[str]) -> Dict[str, Any]:
    """Run NEM 2020 sanity check and save strictly inside reports/refined/."""
    import feature_engineering as fe

    nem = pd.read_parquet(ROOT / "datasets" / "processed" / "hotspots_gcc_nem2020_clean.parquet")
    irs_pts = pd.read_parquet(ROOT / "datasets" / "processed" / "hotspots_irs_2005_clean.parquet")
    polys_2005, areas_2005 = fe.load_metric_polygons(
        ROOT / "datasets" / "processed" / "irs_flood_extent_2005_clean.parquet"
    )
    pts_x, pts_y = fe.to_meters_xy(nem["longitude"].values, nem["latitude"].values)
    core = pd.DataFrame({
        "latitude": nem["latitude"].values,
        "longitude": nem["longitude"].values,
        "x_km": np.round(pts_x / 1000.0, 4),
        "y_km": np.round(pts_y / 1000.0, 4),
    })
    f_ext = fe.compute_polygon_features(pts_x, pts_y, polys_2005, areas_2005, "flood_2005", [500, 1000, 2000])
    f_pts = fe.compute_hotspot_2005_features(pts_x, pts_y, irs_pts)
    X_nem = pd.concat([core, f_ext, f_pts], axis=1)[feature_cols]

    preds = model_pipe.predict(X_nem)
    probs = model_pipe.predict_proba(X_nem)[:, 1]
    nem_out = nem.copy()
    nem_out["pred_class"] = np.where(preds == 1, "High", "Low")
    nem_out["score_high"] = np.round(probs, 4)
    nem_out.to_csv(REPORTS_REF_DIR / "nem2020_future_validation_refined.csv", index=False)

    return {
        "n_nem2020_hotspots": int(len(nem)),
        "predicted_high_count": int((preds == 1).sum()),
        "predicted_low_count": int((preds == 0).sum()),
        "predicted_high_pct": round(100.0 * float((preds == 1).mean()), 1),
        "median_score_high": round(float(np.median(probs)), 4),
        "mean_score_high": round(float(np.mean(probs)), 4),
    }


def main() -> None:
    MODELS_REF_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_REF_DIR.mkdir(parents=True, exist_ok=True)

    df, _ = base_train.load_data_and_manifest()
    tasks = base_train.build_task_subsets(df)

    # Save exact correlation table for original 15 Set_A features vs refined features
    prim_df = tasks["primary_binary"]["df"]
    orig_manifest = json.loads((ROOT / "datasets" / "processed" / "feature_manifest.json").read_text())
    set_a_cols = orig_manifest["recommended_feature_sets_for_stage3"]["set_A_strict_pre_event"]
    prim_df[set_a_cols + ["is_gcc_core"]].corr().round(4).to_csv(
        REPORTS_REF_DIR / "feature_correlations_set_a.csv"
    )
    prim_df[REFINED_FEATURE_SETS["Refined_V1_Dedup"] + ["is_gcc_core"]].corr().round(4).to_csv(
        REPORTS_REF_DIR / "feature_correlations_refined_v1.csv"
    )

    all_summary: List[Dict[str, Any]] = []
    all_folds: List[Dict[str, Any]] = []
    all_oofs: List[pd.DataFrame] = []
    detailed_all: Dict[str, Any] = {}

    for task_name, task in tasks.items():
        detailed_all[task_name] = {}
        print(f"\n=== Task: {task_name} (n={len(task['y'])}, classes={task['classes']}) ===")
        for fs_name, fs_cols in REFINED_FEATURE_SETS.items():
            print(f"  {fs_name} ({len(fs_cols)} features)...")
            s_rows, f_rows, oofs, det = run_refined_cv(task_name, task, fs_name, fs_cols)
            all_summary.extend(s_rows)
            all_folds.extend(f_rows)
            all_oofs.extend(oofs)
            detailed_all[task_name][fs_name] = det
            for r in s_rows:
                gc_str = f" | gcc_r={r['score_corr_with_is_gcc_core']:+.3f}" if r["score_corr_with_is_gcc_core"] is not None else ""
                print(
                    f"    {r['model']:<18} | Acc={r['accuracy']:.3f} | Prec={r['precision']:.3f} | "
                    f"Rec={r['recall']:.3f} | F1={r['f1']:.3f} | PR-AUC={r['pr_auc']:.3f} "
                    f"(±{r['fold_pr_auc_std']:.3f}) | ROC={r['roc_auc']:.3f}{gc_str}"
                )

    ref_df = pd.DataFrame(all_summary)
    ref_df.to_csv(REPORTS_REF_DIR / "model_comparison_refined.csv", index=False)

    fold_df = pd.DataFrame(all_folds)
    fold_df.to_csv(REPORTS_REF_DIR / "fold_metrics_refined.csv", index=False)

    oof_ref_df = pd.concat(all_oofs, ignore_index=True)
    oof_ref_df.to_parquet(REPORTS_REF_DIR / "oof_predictions_refined.parquet", index=False)

    # Also compute gcc_r for ORIGINAL Stage 3 Set_A_pre_event OOF predictions for fair before/after!
    orig_comp = pd.read_csv(ORIG_COMP_CSV)
    orig_set_a = orig_comp[orig_comp["feature_set"] == "Set_A_pre_event"].copy()
    orig_oof = pd.read_parquet(ROOT / "reports" / "oof_predictions.parquet")
    orig_oof_prim = orig_oof[
        (orig_oof["task"] == "primary_binary") & (orig_oof["feature_set"] == "Set_A_pre_event")
    ].merge(prim_df[["record_id", "is_gcc_core"]], on="record_id", how="left")
    orig_gcc_r = {}
    for m in ["DummyBaseline", "LogisticRegression", "RandomForest", "XGBoost"]:
        sub_m = orig_oof_prim[orig_oof_prim["model"] == m]
        orig_gcc_r[m] = round(float(np.corrcoef(sub_m["prob_class_1"], sub_m["is_gcc_core"])[0, 1]), 4)

    orig_set_a["score_corr_with_is_gcc_core"] = np.where(
        orig_set_a["task"] == "primary_binary",
        orig_set_a["model"].map(orig_gcc_r),
        np.nan,
    )
    orig_set_a["fold_pr_auc_std"] = np.nan
    orig_set_a["fold_f1_std"] = np.nan

    before_after = pd.concat([orig_set_a[ref_df.columns], ref_df], ignore_index=True)
    before_after.to_csv(REPORTS_REF_DIR / "before_vs_after_comparison.csv", index=False)

    # Select best refined candidate from primary_binary on Refined_V1 / Refined_V2 (excluding Diag_V3_NoCoords & Dummy)
    cand = ref_df[
        (ref_df["task"] == "primary_binary")
        & (ref_df["feature_set"].isin(["Refined_V1_Dedup", "Refined_V2_LowConfound"]))
        & (ref_df["model"] != "DummyBaseline")
    ].sort_values(by=["pr_auc", "f1", "recall"], ascending=[False, False, False]).reset_index(drop=True)

    win = cand.iloc[0]
    win_fs = str(win["feature_set"])
    win_model = str(win["model"])
    win_cols = REFINED_FEATURE_SETS[win_fs]

    print(
        f"\n>>> Best refined primary_binary model: {win_model} on {win_fs} ({len(win_cols)} feats) "
        f"| PR-AUC={win['pr_auc']:.4f} | F1={win['f1']:.4f} | Recall={win['recall']:.4f} "
        f"| gcc_r={win['score_corr_with_is_gcc_core']:+.3f}"
    )

    prim_task = tasks["primary_binary"]
    best_pipe, best_params = base_train.fit_final_model(
        prim_task["df"], prim_task["y"], prim_task["groups"], win_cols, win_model
    )
    nem_check = run_nem2020_check_refined(best_pipe, win_cols)
    joblib.dump(best_pipe, MODELS_REF_DIR / "best_model_pipeline.joblib")
    with open(MODELS_REF_DIR / "feature_columns.json", "w", encoding="utf-8") as fh:
        json.dump(win_cols, fh, indent=2)

    metadata = {
        "stage": "Stage 3 Refinement (separate from original models/)",
        "selected_model_name": win_model,
        "selected_task": "primary_binary",
        "selected_feature_set": win_fs,
        "feature_count": len(win_cols),
        "n_training_rows": int(len(prim_task["y"])),
        "class_labels": {"0": "Low", "1": "High"},
        "class_counts": {"Low": 270, "High": 260},
        "final_tuned_hyperparameters": best_params,
        "oof_metrics": detailed_all["primary_binary"][win_fs][win_model],
        "score_corr_with_is_gcc_core": float(win["score_corr_with_is_gcc_core"]),
        "validation_strategy": "5-fold outer / 3-fold inner nested StratifiedGroupKFold on spatial_block_3km",
        "calibration_status": "NOT calibrated — outputs are relative severity scores among reported flood hotspots, NOT real-world probabilities of flooding.",
        "scope_warning": "Predicts relative historical severity (Low vs High) among reported hotspot locations. Does NOT confirm unrecorded locations are safe.",
        "nem2020_future_check": nem_check,
    }
    with open(MODELS_REF_DIR / "model_metadata.json", "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2)

    with open(MODELS_REF_DIR / "evaluation_metrics.json", "w", encoding="utf-8") as fh:
        json.dump(
            {
                "original_stage3_gcc_corr": orig_gcc_r,
                "selection_ranking": cand.to_dict(orient="records"),
                "all_tasks_detailed": detailed_all,
                "nem2020_future_check": nem_check,
            },
            fh,
            indent=2,
        )

    # Move nem2020 csv cleanly into reports/refined/ isn't needed if original was overwritten — wait!
    # We'll regenerate original nem2020_future_validation.csv from original models/best_model_pipeline.joblib right after!
    print(f"Saved refined artifacts to: {MODELS_REF_DIR} and {REPORTS_REF_DIR}")


if __name__ == "__main__":
    main()
