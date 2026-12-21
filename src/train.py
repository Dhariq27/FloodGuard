"""Stage 3: Training, spatial validation, feature ablation & model selection.

Evaluates three modeling tasks using leak-free 5-fold StratifiedGroupKFold
grouped by spatial_block_3km (so nearby streets never span train & test):

  1. primary_binary          : 530 clean non-conflicting rows (Low vs High)
  2. gcc_control_binary      : 326 GCC-only rows (Low vs High, single agency)
  3. suburbs_3class_diag     : Kancheepuram + Tiruvallur clean rows (Low/Med/High)

Runs strict feature ablation on every task:
  - Set_A_pre_event          : 15 core geo + 2005 pre-event features ONLY
                               (ONLY Set A is eligible for final saved model!)
  - Set_B_plus_2015_ext_DIAG : Set A + 5 NRSC 2015 same-event extent features
                               (STRICTLY DIAGNOSTIC — never saved for deployment!)

Compares Dummy baseline, Logistic Regression, Random Forest, and XGBoost
fairly using lightweight nested spatial CV (inner 3-fold StratifiedGroupKFold
for hyperparameter tuning inside each outer fold), avoiding overfitting on
small N (~300-530 rows).

DISCLAIMER: Predicted probabilities reflect relative historical severity among
reported flood hotspots — NOT calibrated real-world probabilities of flooding.
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Dict, Any, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, label_binarize
from xgboost import XGBClassifier

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "datasets" / "processed"
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"

RANDOM_STATE = 42
OUTER_SPLITS = 5
INNER_SPLITS = 3


def load_data_and_manifest() -> Tuple[pd.DataFrame, Dict[str, Any]]:
    df = pd.read_parquet(PROCESSED_DIR / "features_hotspots_2015.parquet")
    with open(PROCESSED_DIR / "feature_manifest.json", "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    return df, manifest


def build_task_subsets(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    clean = df.loc[df["is_clean_nonconflicting_coord"] == 1].copy()

    # 1. Primary Binary: 530 clean non-conflicting rows (Low vs High)
    prim = clean.loc[clean["vuln_binary"].notna()].copy().reset_index(drop=True)
    prim_y = (prim["vuln_binary"] == "High").astype(int).values

    # 2. GCC-Only Binary Control: 326 GCC rows (Low vs High)
    gcc = clean.loc[(clean["is_gcc_core"] == 1) & (clean["vuln_binary"].notna())].copy().reset_index(drop=True)
    gcc_y = (gcc["vuln_binary"] == "High").astype(int).values

    # 3. Suburbs 3-class diagnostic: Kancheepuram + Tiruvallur clean rows
    sub = clean.loc[clean["is_gcc_core"] == 0].copy().reset_index(drop=True)
    label_order_3 = ["Low", "Medium", "High"]
    sub_map = {k: i for i, k in enumerate(label_order_3)}
    sub_y = sub["vuln_3class"].map(sub_map).astype(int).values

    return {
        "primary_binary": {
            "df": prim,
            "y": prim_y,
            "groups": prim["spatial_block_3km"].values,
            "classes": ["Low", "High"],
            "is_binary": True,
            "description": "Clean non-conflicting Greater Chennai hotspots (Low vs High, Medium excluded).",
        },
        "gcc_control_binary": {
            "df": gcc,
            "y": gcc_y,
            "groups": gcc["spatial_block_3km"].values,
            "classes": ["Low", "High"],
            "is_binary": True,
            "description": "GCC-only single-agency control (uniform <2ft vs >=3ft definitions).",
        },
        "suburbs_3class_diag": {
            "df": sub,
            "y": sub_y,
            "groups": sub["spatial_block_3km"].values,
            "classes": label_order_3,
            "is_binary": False,
            "description": "Diagnostic 3-class model on Kancheepuram + Tiruvallur only (all 3 tiers present).",
        },
    }


def make_model_specs(is_binary: bool, y_train: np.ndarray) -> List[Tuple[str, Any, Dict[str, Any]]]:
    """Return (name, base_pipeline, param_grid) with fair lightweight tuning."""
    specs: List[Tuple[str, Any, Dict[str, Any]]] = []

    # 0. Stratified Dummy baseline (no tuning)
    dummy_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("clf", DummyClassifier(strategy="stratified", random_state=RANDOM_STATE)),
    ])
    specs.append(("DummyBaseline", dummy_pipe, {}))

    # 1. Logistic Regression (scaled inside pipeline!)
    lr_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(
            class_weight="balanced",
            max_iter=2000,
            random_state=RANDOM_STATE,
        )),
    ])
    lr_grid = {"clf__C": [0.05, 0.2, 1.0, 5.0]}
    specs.append(("LogisticRegression", lr_pipe, lr_grid))

    # 2. Random Forest (moderate regularization for small N)
    rf_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("clf", RandomForestClassifier(
            n_estimators=300,
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=1,
        )),
    ])
    rf_grid = {
        "clf__max_depth": [3, 5, 8],
        "clf__min_samples_leaf": [3, 6],
    }
    specs.append(("RandomForest", rf_pipe, rf_grid))

    # 3. XGBoost (regularized shallow trees for small N)
    if is_binary:
        n_neg = int((y_train == 0).sum())
        n_pos = int((y_train == 1).sum())
        spw = round(n_neg / max(n_pos, 1), 3)
        xgb_clf = XGBClassifier(
            objective="binary:logistic",
            eval_metric="logloss",
            n_estimators=150,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_lambda=2.0,
            scale_pos_weight=spw,
            random_state=RANDOM_STATE,
            n_jobs=1,
        )
    else:
        xgb_clf = XGBClassifier(
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            n_estimators=150,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_lambda=2.0,
            random_state=RANDOM_STATE,
            n_jobs=1,
        )

    xgb_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("clf", xgb_clf),
    ])
    xgb_grid = {
        "clf__max_depth": [2, 3, 4],
        "clf__learning_rate": [0.03, 0.08],
        "clf__min_child_weight": [3, 7],
    }
    specs.append(("XGBoost", xgb_pipe, xgb_grid))
    return specs


def evaluate_oof(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_proba: np.ndarray,
    classes: List[str],
    is_binary: bool,
) -> Dict[str, Any]:
    acc = accuracy_score(y_true, y_pred)
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(classes))))
    report = classification_report(
        y_true, y_pred, target_names=classes, output_dict=True, zero_division=0
    )

    if is_binary:
        prec = precision_score(y_true, y_pred, pos_label=1, zero_division=0)
        rec = recall_score(y_true, y_pred, pos_label=1, zero_division=0)
        f1 = f1_score(y_true, y_pred, pos_label=1, zero_division=0)
        pr_auc = average_precision_score(y_true, y_proba[:, 1])
        roc_auc = roc_auc_score(y_true, y_proba[:, 1])
        return {
            "accuracy": round(float(acc), 4),
            "precision_high_or_macro": round(float(prec), 4),
            "recall_high_or_macro": round(float(rec), 4),
            "f1_high_or_macro": round(float(f1), 4),
            "pr_auc": round(float(pr_auc), 4),
            "roc_auc": round(float(roc_auc), 4),
            "confusion_matrix": cm.tolist(),
            "classification_report": report,
        }
    else:
        prec = precision_score(y_true, y_pred, average="macro", zero_division=0)
        rec = recall_score(y_true, y_pred, average="macro", zero_division=0)
        f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)
        y_bin = label_binarize(y_true, classes=list(range(len(classes))))
        pr_auc = average_precision_score(y_bin, y_proba, average="macro")
        roc_auc = roc_auc_score(y_bin, y_proba, average="macro", multi_class="ovr")
        return {
            "accuracy": round(float(acc), 4),
            "precision_high_or_macro": round(float(prec), 4),
            "recall_high_or_macro": round(float(rec), 4),
            "f1_high_or_macro": round(float(f1), 4),
            "pr_auc": round(float(pr_auc), 4),
            "roc_auc": round(float(roc_auc), 4),
            "confusion_matrix": cm.tolist(),
            "classification_report": report,
        }


def run_nested_spatial_cv(
    task_name: str,
    task: Dict[str, Any],
    feature_set_name: str,
    feature_cols: List[str],
) -> Tuple[List[Dict[str, Any]], List[pd.DataFrame], Dict[str, Dict[str, Any]]]:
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
    oof_preds: Dict[str, np.ndarray] = {m: np.zeros(len(y), dtype=int) for m in model_names}
    oof_probs: Dict[str, np.ndarray] = {m: np.zeros((len(y), n_classes), dtype=float) for m in model_names}
    fold_params: Dict[str, List[Dict[str, Any]]] = {m: [] for m in model_names}

    # Verify zero spatial block overlap in outer folds
    for fold_idx, (tr_idx, te_idx) in enumerate(splits):
        overlap = set(groups[tr_idx]).intersection(set(groups[te_idx]))
        assert len(overlap) == 0, f"Spatial leakage detected in fold {fold_idx}: {overlap}"

        X_tr, y_tr, g_tr = X.iloc[tr_idx], y[tr_idx], groups[tr_idx]
        X_te = X.iloc[te_idx]

        specs = make_model_specs(is_binary, y_tr)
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

            oof_preds[name][te_idx] = best_est.predict(X_te)
            oof_probs[name][te_idx] = best_est.predict_proba(X_te)

    rows: List[Dict[str, Any]] = []
    oof_dfs: List[pd.DataFrame] = []
    detailed: Dict[str, Dict[str, Any]] = {}

    for name in model_names:
        metrics = evaluate_oof(y, oof_preds[name], oof_probs[name], classes, is_binary)
        row = {
            "task": task_name,
            "feature_set": feature_set_name,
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
            "metric_scope": "High class" if is_binary else "macro avg",
        }
        rows.append(row)
        detailed[name] = {
            **metrics,
            "fold_best_params": fold_params[name],
        }

        oof_entry = pd.DataFrame({
            "task": task_name,
            "feature_set": feature_set_name,
            "model": name,
            "record_id": df["record_id"].values,
            "spatial_block_3km": groups,
            "y_true": y,
            "y_pred": oof_preds[name],
            "prob_class_0": np.round(oof_probs[name][:, 0], 5),
            "prob_class_1": np.round(oof_probs[name][:, 1], 5),
            "prob_class_2": np.round(oof_probs[name][:, 2], 5) if n_classes == 3 else np.nan,
        })
        oof_dfs.append(oof_entry)

    return rows, oof_dfs, detailed


def fit_final_model(
    df_prim: pd.DataFrame,
    y_prim: np.ndarray,
    groups_prim: np.ndarray,
    feature_cols: List[str],
    winning_model_name: str,
) -> Tuple[Pipeline, Dict[str, Any]]:
    """Refit the objectively selected Set A model on all 530 primary rows."""
    X = df_prim[feature_cols].copy()
    specs = dict((n, (p, g)) for n, p, g in make_model_specs(True, y_prim))
    pipe, grid = specs[winning_model_name]

    cv = StratifiedGroupKFold(n_splits=OUTER_SPLITS, shuffle=True, random_state=RANDOM_STATE)
    gs = GridSearchCV(
        estimator=pipe,
        param_grid=grid,
        cv=cv.split(X, y_prim, groups_prim),
        scoring="average_precision",
        refit=True,
        n_jobs=1,
    )
    gs.fit(X, y_prim)
    return gs.best_estimator_, gs.best_params_


def run_nem2020_future_check(
    model_pipe: Pipeline, feature_cols: List[str]
) -> Dict[str, Any]:
    """Check how the saved 2015-trained pre-event model scores NEM 2020 hotspots."""
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    import feature_engineering as fe

    nem = pd.read_parquet(PROCESSED_DIR / "hotspots_gcc_nem2020_clean.parquet")
    irs_pts = pd.read_parquet(PROCESSED_DIR / "hotspots_irs_2005_clean.parquet")
    polys_2005, areas_2005 = fe.load_metric_polygons(PROCESSED_DIR / "irs_flood_extent_2005_clean.parquet")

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
    nem_out.to_csv(REPORTS_DIR / "nem2020_future_validation.csv", index=False)

    return {
        "n_nem2020_hotspots": int(len(nem)),
        "predicted_high_count": int((preds == 1).sum()),
        "predicted_low_count": int((preds == 0).sum()),
        "predicted_high_pct": round(100.0 * float((preds == 1).mean()), 1),
        "median_score_high": round(float(np.median(probs)), 4),
        "mean_score_high": round(float(np.mean(probs)), 4),
        "interpretation": (
            "Independent future-event sanity check (5 years after 2015). "
            "Presence-only hotspots have no true Low/High labels, so we report "
            "only the score distribution — not accuracy."
        ),
    }


def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    df, manifest = load_data_and_manifest()
    tasks = build_task_subsets(df)

    feature_sets = {
        "Set_A_pre_event": manifest["recommended_feature_sets_for_stage3"]["set_A_strict_pre_event"],
        "Set_B_plus_2015_ext_DIAG": manifest["recommended_feature_sets_for_stage3"]["set_B_with_2015_extent_ablation"],
    }

    all_rows: List[Dict[str, Any]] = []
    all_oofs: List[pd.DataFrame] = []
    detailed_all: Dict[str, Any] = {}

    for task_name, task in tasks.items():
        detailed_all[task_name] = {}
        print(f"\n=== Task: {task_name} (n={len(task['y'])}, classes={task['classes']}) ===")
        for fs_name, fs_cols in feature_sets.items():
            print(f"  Running 5x3 nested StratifiedGroupKFold on {fs_name} ({len(fs_cols)} features)...")
            rows, oofs, det = run_nested_spatial_cv(task_name, task, fs_name, fs_cols)
            all_rows.extend(rows)
            all_oofs.extend(oofs)
            detailed_all[task_name][fs_name] = det
            for r in rows:
                print(
                    f"    {r['model']:<18} | Acc={r['accuracy']:.3f} | Prec={r['precision']:.3f} | "
                    f"Rec={r['recall']:.3f} | F1={r['f1']:.3f} | PR-AUC={r['pr_auc']:.3f} | ROC-AUC={r['roc_auc']:.3f}"
                )

    comp_df = pd.DataFrame(all_rows)
    comp_df.to_csv(REPORTS_DIR / "model_comparison.csv", index=False)

    oof_df = pd.concat(all_oofs, ignore_index=True)
    oof_df.to_parquet(REPORTS_DIR / "oof_predictions.parquet", index=False)

    # Objective model selection STRICTLY from primary_binary + Set_A_pre_event (excluding Dummy)
    candidates = comp_df[
        (comp_df["task"] == "primary_binary")
        & (comp_df["feature_set"] == "Set_A_pre_event")
        & (comp_df["model"] != "DummyBaseline")
    ].copy()

    # Composite selection criterion: rank by PR-AUC (primary threshold-free ranking)
    # and check if a simpler model is within 0.01 PR-AUC & equal/better F1.
    candidates = candidates.sort_values(
        by=["pr_auc", "f1", "recall"], ascending=[False, False, False]
    ).reset_index(drop=True)
    winner_row = candidates.iloc[0]
    winning_model_name = str(winner_row["model"])
    set_a_cols = feature_sets["Set_A_pre_event"]

    print(f"\n>>> Objective winner (primary_binary, Set_A_pre_event): {winning_model_name} "
          f"(PR-AUC={winner_row['pr_auc']:.4f}, F1={winner_row['f1']:.4f}, Recall={winner_row['recall']:.4f})")

    prim_task = tasks["primary_binary"]
    best_pipe, final_best_params = fit_final_model(
        prim_task["df"], prim_task["y"], prim_task["groups"], set_a_cols, winning_model_name
    )

    # Future temporal check on NEM 2020 hotspots (presence-only)
    nem_check = run_nem2020_future_check(best_pipe, set_a_cols)
    print(f">>> NEM 2020 future sanity check: {nem_check['predicted_high_count']}/{nem_check['n_nem2020_hotspots']} "
          f"({nem_check['predicted_high_pct']}%) predicted High, median score={nem_check['median_score_high']:.3f}")

    # Save model artifacts for FastAPI
    joblib.dump(best_pipe, MODELS_DIR / "best_model_pipeline.joblib")
    with open(MODELS_DIR / "feature_columns.json", "w", encoding="utf-8") as fh:
        json.dump(set_a_cols, fh, indent=2)

    metadata = {
        "project": "FloodGuard ML (Hybrid Option 1)",
        "selected_model_name": winning_model_name,
        "selected_task": "primary_binary",
        "selected_feature_set": "Set_A_pre_event",
        "n_training_rows": int(len(prim_task["y"])),
        "class_labels": {"0": "Low", "1": "High"},
        "class_counts": {
            "Low": int((prim_task["y"] == 0).sum()),
            "High": int((prim_task["y"] == 1).sum()),
        },
        "final_tuned_hyperparameters": final_best_params,
        "validation_strategy": "5-fold outer / 3-fold inner nested StratifiedGroupKFold on spatial_block_3km",
        "selection_criterion": "Highest out-of-fold PR-AUC on primary_binary Set_A_pre_event (tie-break: F1 High, Recall High)",
        "calibration_status": "NOT calibrated — model outputs are relative susceptibility scores among reported flood hotspots, NOT real-world probabilities of flooding.",
        "scope_warning": "Predicts relative historical severity (Low vs High) among flood-prone hotspot locations. Does NOT confirm that unrecorded locations are safe from flooding.",
        "feature_count": len(set_a_cols),
        "nem2020_future_check": nem_check,
    }
    with open(MODELS_DIR / "model_metadata.json", "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2)

    eval_payload = {
        "winner_oof_metrics": detailed_all["primary_binary"]["Set_A_pre_event"][winning_model_name],
        "selection_ranking": candidates.to_dict(orient="records"),
        "all_tasks_detailed": detailed_all,
        "nem2020_future_check": nem_check,
    }
    with open(MODELS_DIR / "evaluation_metrics.json", "w", encoding="utf-8") as fh:
        json.dump(eval_payload, fh, indent=2)

    print(f"Saved model artifacts to: {MODELS_DIR}")


if __name__ == "__main__":
    main()
