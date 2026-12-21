"""Stage 3 Refinement: Comparison plots & per-fold stability analysis.

Reads ONLY from reports/refined/, models/refined/, and read-only original
reports/model_comparison.csv. Saves ALL outputs inside reports/refined/.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import ConfusionMatrixDisplay, classification_report

ROOT = Path(__file__).resolve().parent.parent
MODELS_REF = ROOT / "models" / "refined"
REPORTS_REF = ROOT / "reports" / "refined"


def plot_before_vs_after(ba: pd.DataFrame) -> None:
    fs_order = [
        ("Set_A_pre_event", "Orig Set A\n(15 feats)", "#718096"),
        ("Refined_V1_Dedup", "V1 Dedup\n(9 feats)", "#2b6cb0"),
        ("Refined_V2_LowConfound", "V2 LowConf\n(7 feats)", "#2f855a"),
        ("Diag_V3_NoCoords", "V3 NoCoords\n(5 feats, diag)", "#d69e2e"),
    ]
    tasks = [
        ("primary_binary", "Primary Binary (n=530)"),
        ("gcc_control_binary", "GCC-Only Control (n=326)"),
        ("suburbs_3class_diag", "Kanch+Tiruv 3-Class Diag"),
    ]
    models = ["LogisticRegression", "RandomForest", "XGBoost"]
    x = np.arange(len(models))
    w = 0.2

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), sharey=True)
    for ax, (t_key, t_title) in zip(axes, tasks):
        for i, (fs_key, fs_lbl, col) in enumerate(fs_order):
            sub = ba[(ba["task"] == t_key) & (ba["feature_set"] == fs_key)].set_index("model")
            vals = [float(sub.loc[m, "pr_auc"]) for m in models]
            bars = ax.bar(x + (i - 1.5) * w, vals, w, label=fs_lbl, color=col)
            for b in bars:
                h = b.get_height()
                ax.text(b.get_x() + b.get_width() / 2, h + 0.012, f"{h:.2f}", ha="center", va="bottom", fontsize=6.5, rotation=90)
        ax.set_xticks(x)
        ax.set_xticklabels(["LogReg", "RF", "XGB"])
        ax.set_ylim(0, 0.85)
        ax.set_title(t_title, fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)

    axes[0].set_ylabel("Out-of-Fold PR-AUC (5-Fold Spatial GroupKFold)")
    axes[0].legend(fontsize=7.5, loc="upper left")
    fig.suptitle("Stage 3 Original vs. Refined Feature Sets — PR-AUC Comparison", fontsize=12, y=1.02)
    fig.tight_layout()
    fig.savefig(REPORTS_REF / "before_vs_after_pr_auc.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_gcc_confounding(ba: pd.DataFrame) -> None:
    sub = ba[(ba["task"] == "primary_binary") & (ba["model"] != "DummyBaseline")].copy()
    fs_order = ["Set_A_pre_event", "Refined_V1_Dedup", "Refined_V2_LowConfound", "Diag_V3_NoCoords"]
    labels = ["Orig Set A\n(15)", "V1 Dedup\n(9)", "V2 LowConf\n(7)", "V3 NoCoords\n(5)"]
    models = ["LogisticRegression", "RandomForest", "XGBoost"]
    colors = {"LogisticRegression": "#2b6cb0", "RandomForest": "#2f855a", "XGBoost": "#c53030"}

    x = np.arange(len(fs_order))
    w = 0.25
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    for i, m in enumerate(models):
        vals = []
        for fs in fs_order:
            row = sub[(sub["feature_set"] == fs) & (sub["model"] == m)]
            vals.append(float(row["score_corr_with_is_gcc_core"].iloc[0]))
        bars = ax.bar(x + (i - 1) * w, vals, w, label=m, color=colors[m])
        for b in bars:
            h = b.get_height()
            va = "top" if h < 0 else "bottom"
            off = -0.015 if h < 0 else 0.015
            ax.text(b.get_x() + b.get_width() / 2, h + off, f"{h:+.2f}", ha="center", va=va, fontsize=7.5)

    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Corr(predicted High score, is_gcc_core)")
    ax.set_title("Geographic / Agency Confounding Check (Primary Binary, n=530)\nCloser to 0 = less GCC vs. suburb baseline bias")
    ax.set_ylim(-0.75, 0.2)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(REPORTS_REF / "gcc_confounding_check.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_fold_stability(folds: pd.DataFrame, win_fs: str) -> None:
    sub = folds[
        (folds["task"] == "primary_binary")
        & (folds["feature_set"] == win_fs)
        & (folds["model"] != "DummyBaseline")
    ].copy()
    colors = {"LogisticRegression": "#2b6cb0", "RandomForest": "#2f855a", "XGBoost": "#c53030"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))

    for m, grp in sub.groupby("model"):
        grp = grp.sort_values("fold")
        axes[0].plot(grp["fold"], grp["pr_auc"], marker="o", label=m, color=colors[m], linewidth=2)
        axes[1].plot(grp["fold"], grp["recall"], marker="s", label=m, color=colors[m], linewidth=2)

    axes[0].set_title(f"PR-AUC Across Spatial Folds\n(primary_binary, {win_fs})")
    axes[0].set_xlabel("Spatial Fold (3 km blocks)")
    axes[0].set_ylabel("PR-AUC")
    axes[0].set_ylim(0.25, 0.9)
    axes[0].set_xticks([1, 2, 3, 4, 5])
    axes[0].grid(alpha=0.35)
    axes[0].legend(fontsize=8)

    axes[1].set_title(f"Recall (High) Across Spatial Folds\n(primary_binary, {win_fs})")
    axes[1].set_xlabel("Spatial Fold (3 km blocks)")
    axes[1].set_ylabel("Recall (High)")
    axes[1].set_ylim(0.25, 0.9)
    axes[1].set_xticks([1, 2, 3, 4, 5])
    axes[1].grid(alpha=0.35)

    fig.tight_layout()
    fig.savefig(REPORTS_REF / "fold_stability_primary.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_refined_confusion_matrices(oof: pd.DataFrame, win_fs: str) -> None:
    sub = oof[(oof["task"] == "primary_binary") & (oof["feature_set"] == win_fs)]
    models = ["LogisticRegression", "RandomForest", "XGBoost"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, m in zip(axes, models):
        d = sub[sub["model"] == m]
        ConfusionMatrixDisplay.from_predictions(
            d["y_true"], d["y_pred"], display_labels=["Low", "High"], cmap="Blues", colorbar=False, ax=ax
        )
        ax.set_title(f"{m}\n({win_fs})")
    fig.suptitle(f"Refined Out-of-Fold Confusion Matrices — Primary Binary (n=530)", fontsize=12, y=1.02)
    fig.tight_layout()
    fig.savefig(REPORTS_REF / "confusion_matrices_refined_primary.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_refined_feature_importance(win_name: str, win_fs: str) -> None:
    pipe = joblib.load(MODELS_REF / "best_model_pipeline.joblib")
    cols = json.loads((MODELS_REF / "feature_columns.json").read_text())
    clf = pipe.named_steps["clf"]
    if hasattr(clf, "feature_importances_"):
        vals = np.asarray(clf.feature_importances_, dtype=float)
        colors = ["#2b6cb0"] * len(vals)
        xlabel = f"Feature Importance ({win_name})"
    else:
        coef = np.asarray(clf.coef_[0], dtype=float)
        vals = np.abs(coef)
        colors = ["#c53030" if c > 0 else "#2b6cb0" for c in coef]
        xlabel = "|Standardized Coefficient| (LogisticRegression)"

    order = np.argsort(vals)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.barh([cols[i] for i in order], vals[order], color=[colors[i] for i in order])
    ax.set_xlabel(xlabel)
    ax.set_title(f"Refined Model Feature Importance ({win_name} on {win_fs})\n(Red = pushes High, Blue = pushes Low, if linear)")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(REPORTS_REF / "feature_importance_refined.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def write_classification_reports(oof: pd.DataFrame) -> None:
    lines = ["FloodGuard ML — Stage 3 Refinement Out-of-Fold Classification Reports", "=" * 72, ""]
    for (task, fs), grp in oof.groupby(["task", "feature_set"]):
        classes = ["Low", "High"] if task != "suburbs_3class_diag" else ["Low", "Medium", "High"]
        lines.append(f"TASK: {task}  |  FEATURES: {fs}")
        lines.append("-" * 72)
        for m in ["DummyBaseline", "LogisticRegression", "RandomForest", "XGBoost"]:
            d = grp[grp["model"] == m]
            lines.append(f"\nModel: {m}")
            lines.append(classification_report(d["y_true"], d["y_pred"], target_names=classes, zero_division=0))
    (REPORTS_REF / "classification_reports_refined.txt").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    ba = pd.read_csv(REPORTS_REF / "before_vs_after_comparison.csv")
    folds = pd.read_csv(REPORTS_REF / "fold_metrics_refined.csv")
    oof = pd.read_parquet(REPORTS_REF / "oof_predictions_refined.parquet")
    meta = json.loads((MODELS_REF / "model_metadata.json").read_text())

    win_fs = meta["selected_feature_set"]
    win_name = meta["selected_model_name"]

    plot_before_vs_after(ba)
    plot_gcc_confounding(ba)
    plot_fold_stability(folds, win_fs)
    plot_refined_confusion_matrices(oof, win_fs)
    plot_refined_feature_importance(win_name, win_fs)
    write_classification_reports(oof)
    print("Refined evaluation plots and reports generated in reports/refined/.")


if __name__ == "__main__":
    main()
