"""Stage 3: Generate evaluation visualizations and classification reports.

Reads saved out-of-fold predictions from reports/oof_predictions.parquet,
model_comparison.csv, and models/best_model_pipeline.joblib to produce:
  - reports/confusion_matrices_primary.png
  - reports/model_comparison_pr_auc.png
  - reports/pr_curves_primary_set_a.png
  - reports/feature_importance_winner.png
  - reports/confusion_matrices_diagnostics.png
  - reports/classification_reports.txt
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
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, precision_recall_curve, average_precision_score

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"


def plot_primary_confusion_matrices(oof: pd.DataFrame) -> None:
    sub = oof[(oof["task"] == "primary_binary") & (oof["feature_set"] == "Set_A_pre_event")]
    models = ["LogisticRegression", "RandomForest", "XGBoost"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, m in zip(axes, models):
        d = sub[sub["model"] == m]
        ConfusionMatrixDisplay.from_predictions(
            d["y_true"], d["y_pred"],
            display_labels=["Low", "High"],
            cmap="Blues",
            colorbar=False,
            ax=ax,
        )
        ax.set_title(f"{m}\n(Primary Binary, Set A)")
    fig.suptitle("Out-of-Fold Confusion Matrices — 5-Fold Spatial GroupKFold (n=530)", fontsize=12, y=1.02)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "confusion_matrices_primary.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_diagnostic_confusion_matrices(oof: pd.DataFrame, winner_name: str) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    # GCC control binary
    gcc = oof[
        (oof["task"] == "gcc_control_binary")
        & (oof["feature_set"] == "Set_A_pre_event")
        & (oof["model"] == winner_name)
    ]
    ConfusionMatrixDisplay.from_predictions(
        gcc["y_true"], gcc["y_pred"],
        display_labels=["Low", "High"],
        cmap="Greens",
        colorbar=False,
        ax=axes[0],
    )
    axes[0].set_title(f"GCC-Only Control ({winner_name})\nSet A Pre-Event (n={len(gcc)})")

    # Suburbs 3-class diagnostic
    sub3 = oof[
        (oof["task"] == "suburbs_3class_diag")
        & (oof["feature_set"] == "Set_A_pre_event")
        & (oof["model"] == winner_name)
    ]
    ConfusionMatrixDisplay.from_predictions(
        sub3["y_true"], sub3["y_pred"],
        display_labels=["Low", "Medium", "High"],
        cmap="Oranges",
        colorbar=False,
        ax=axes[1],
    )
    axes[1].set_title(f"Kanch + Tiruv 3-Class Diag ({winner_name})\nSet A Pre-Event (n={len(sub3)})")

    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "confusion_matrices_diagnostics.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_model_comparison(comp: pd.DataFrame) -> None:
    tasks = [
        ("primary_binary", "Primary Binary (Low vs High, n=530)"),
        ("gcc_control_binary", "GCC-Only Control (Low vs High, n=326)"),
        ("suburbs_3class_diag", "Kanch+Tiruv 3-Class Diag"),
    ]
    models = ["DummyBaseline", "LogisticRegression", "RandomForest", "XGBoost"]
    x = np.arange(len(models))
    width = 0.36

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
    for ax, (t_key, t_title) in zip(axes, tasks):
        sub_a = comp[(comp["task"] == t_key) & (comp["feature_set"] == "Set_A_pre_event")].set_index("model")
        sub_b = comp[(comp["task"] == t_key) & (comp["feature_set"] == "Set_B_plus_2015_ext_DIAG")].set_index("model")
        vals_a = [sub_a.loc[m, "pr_auc"] for m in models]
        vals_b = [sub_b.loc[m, "pr_auc"] for m in models]

        b1 = ax.bar(x - width / 2, vals_a, width, label="Set A (2005 pre-event)", color="#2b6cb0")
        b2 = ax.bar(x + width / 2, vals_b, width, label="Set B (+2015 ext, DIAG)", color="#a0aec0", hatch="//")
        ax.set_xticks(x)
        ax.set_xticklabels(["Dummy", "LogReg", "RF", "XGB"], fontsize=9)
        ax.set_ylim(0, 1.0)
        ax.set_title(t_title, fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for rect in b1:
            h = rect.get_height()
            ax.text(rect.get_x() + rect.get_width() / 2, h + 0.015, f"{h:.2f}", ha="center", va="bottom", fontsize=7.5)
        for rect in b2:
            h = rect.get_height()
            ax.text(rect.get_x() + rect.get_width() / 2, h + 0.015, f"{h:.2f}", ha="center", va="bottom", fontsize=7.5)

    axes[0].set_ylabel("Out-of-Fold PR-AUC")
    axes[0].legend(loc="upper left", fontsize=8)
    fig.suptitle("Spatial GroupKFold Model Comparison & Feature Ablation (PR-AUC)", fontsize=12, y=1.02)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "model_comparison_pr_auc.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_pr_curves(oof: pd.DataFrame) -> None:
    sub = oof[(oof["task"] == "primary_binary") & (oof["feature_set"] == "Set_A_pre_event")]
    fig, ax = plt.subplots(figsize=(6.5, 5))
    colors = {
        "LogisticRegression": "#2b6cb0",
        "RandomForest": "#2f855a",
        "XGBoost": "#c53030",
        "DummyBaseline": "#718096",
    }
    for m in ["LogisticRegression", "RandomForest", "XGBoost", "DummyBaseline"]:
        d = sub[sub["model"] == m]
        prec, rec, _ = precision_recall_curve(d["y_true"], d["prob_class_1"])
        ap = average_precision_score(d["y_true"], d["prob_class_1"])
        ls = "--" if m == "DummyBaseline" else "-"
        ax.plot(rec, prec, label=f"{m} (PR-AUC={ap:.3f})", color=colors[m], linestyle=ls, linewidth=2)

    prevalence = float(sub[sub["model"] == "XGBoost"]["y_true"].mean())
    ax.axhline(prevalence, color="#a0aec0", linestyle=":", label=f"No-skill prevalence ({prevalence:.2f})")
    ax.set_xlabel("Recall (High Severity Class)")
    ax.set_ylabel("Precision (High Severity Class)")
    ax.set_title("Precision-Recall Curves — Primary Binary, Set A (Pre-Event)")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.grid(alpha=0.3)
    ax.legend(loc="lower left", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "pr_curves_primary_set_a.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_feature_importance(winner_name: str) -> None:
    pipe = joblib.load(MODELS_DIR / "best_model_pipeline.joblib")
    with open(MODELS_DIR / "feature_columns.json", "r", encoding="utf-8") as fh:
        cols = json.load(fh)

    clf = pipe.named_steps["clf"]
    if hasattr(clf, "feature_importances_"):
        vals = np.asarray(clf.feature_importances_, dtype=float)
        xlabel = f"Feature Importance ({winner_name})"
        colors = ["#2b6cb0"] * len(vals)
    elif hasattr(clf, "coef_"):
        coef = np.asarray(clf.coef_[0], dtype=float)
        vals = np.abs(coef)
        xlabel = "|Standardized Coefficient| (LogisticRegression)"
        colors = ["#c53030" if c > 0 else "#2b6cb0" for c in coef]
    else:
        return

    order = np.argsort(vals)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.barh([cols[i] for i in order], vals[order], color=[colors[i] for i in order])
    ax.set_xlabel(xlabel)
    ax.set_title(f"Feature Importance — Selected Model ({winner_name}, Set A Pre-Event)\n"
                 f"(Red = pushes toward High, Blue = toward Low, if linear)")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "feature_importance_winner.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def write_classification_reports(oof: pd.DataFrame) -> None:
    lines = ["FloodGuard ML — Stage 3 Out-of-Fold Classification Reports", "=" * 68, ""]
    for (task, fs), grp in oof.groupby(["task", "feature_set"]):
        classes = ["Low", "High"] if task != "suburbs_3class_diag" else ["Low", "Medium", "High"]
        lines.append(f"TASK: {task}  |  FEATURES: {fs}")
        lines.append("-" * 68)
        for m in ["DummyBaseline", "LogisticRegression", "RandomForest", "XGBoost"]:
            d = grp[grp["model"] == m]
            lines.append(f"\nModel: {m}")
            lines.append(classification_report(d["y_true"], d["y_pred"], target_names=classes, zero_division=0))
        lines.append("")
    (REPORTS_DIR / "classification_reports.txt").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    comp = pd.read_csv(REPORTS_DIR / "model_comparison.csv")
    oof = pd.read_parquet(REPORTS_DIR / "oof_predictions.parquet")
    with open(MODELS_DIR / "model_metadata.json", "r", encoding="utf-8") as fh:
        meta = json.load(fh)
    winner_name = meta["selected_model_name"]

    plot_primary_confusion_matrices(oof)
    plot_diagnostic_confusion_matrices(oof, winner_name)
    plot_model_comparison(comp)
    plot_pr_curves(oof)
    plot_feature_importance(winner_name)
    write_classification_reports(oof)
    print("Evaluation plots and classification_reports.txt generated successfully.")


if __name__ == "__main__":
    main()
