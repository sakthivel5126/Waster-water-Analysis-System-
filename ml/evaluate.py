"""Comprehensive evaluation utilities for multiclass classification."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.preprocessing import label_binarize


def _downsample_curve(x: np.ndarray, y: np.ndarray, max_points: int = 40) -> list[dict[str, float]]:
    if len(x) <= max_points:
        idxs = np.arange(len(x))
    else:
        idxs = np.linspace(0, len(x) - 1, max_points).astype(int)
    return [{"x": round(float(x[i]), 4), "y": round(float(y[i]), 4)} for i in idxs]


def evaluate_classifier(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_proba: np.ndarray | None,
    class_labels: list[str],
) -> dict[str, Any]:
    """Compute held-out test metrics, confusion matrix, ROC & PR curves."""
    n_classes = len(class_labels)
    labels_idx = list(range(n_classes))

    acc = float(accuracy_score(y_true, y_pred))
    bal_acc = float(balanced_accuracy_score(y_true, y_pred))
    prec_macro = float(precision_score(y_true, y_pred, average="macro", zero_division=0))
    rec_macro = float(recall_score(y_true, y_pred, average="macro", zero_division=0))
    f1_macro = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    prec_weighted = float(precision_score(y_true, y_pred, average="weighted", zero_division=0))
    rec_weighted = float(recall_score(y_true, y_pred, average="weighted", zero_division=0))
    f1_weighted = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))

    cm = confusion_matrix(y_true, y_pred, labels=labels_idx).tolist()
    report_dict = classification_report(
        y_true, y_pred, labels=labels_idx, target_names=class_labels, output_dict=True, zero_division=0
    )

    per_class = []
    for cls in class_labels:
        r = report_dict.get(cls, {})
        per_class.append(
            {
                "category": cls,
                "precision": round(float(r.get("precision", 0.0)), 4),
                "recall": round(float(r.get("recall", 0.0)), 4),
                "f1_score": round(float(r.get("f1-score", 0.0)), 4),
                "support": int(r.get("support", 0)),
            }
        )

    result: dict[str, Any] = {
        "accuracy": round(acc, 4),
        "balanced_accuracy": round(bal_acc, 4),
        "precision_macro": round(prec_macro, 4),
        "recall_macro": round(rec_macro, 4),
        "f1_macro": round(f1_macro, 4),
        "precision_weighted": round(prec_weighted, 4),
        "recall_weighted": round(rec_weighted, 4),
        "f1_weighted": round(f1_weighted, 4),
        "confusion_matrix": cm,
        "class_labels": class_labels,
        "per_class": per_class,
        "misclassified_count": int((y_true != y_pred).sum()),
        "total_samples": int(len(y_true)),
    }

    if y_proba is not None:
        try:
            y_bin = label_binarize(y_true, classes=labels_idx)
            roc_auc_ovr_macro = float(roc_auc_score(y_bin, y_proba, average="macro", multi_class="ovr"))
            roc_auc_ovr_weighted = float(roc_auc_score(y_bin, y_proba, average="weighted", multi_class="ovr"))
            ll = float(log_loss(y_true, y_proba, labels=labels_idx))

            # Multiclass Brier score
            brier = float(np.mean(np.sum((y_proba - y_bin) ** 2, axis=1)))

            roc_curves: dict[str, Any] = {}
            pr_curves: dict[str, Any] = {}
            for i, cls in enumerate(class_labels):
                fpr, tpr, _ = roc_curve(y_bin[:, i], y_proba[:, i])
                cls_auc = float(roc_auc_score(y_bin[:, i], y_proba[:, i]))
                roc_curves[cls] = {
                    "auc": round(cls_auc, 4),
                    "points": _downsample_curve(fpr, tpr, max_points=35),
                }

                prec_c, rec_c, _ = precision_recall_curve(y_bin[:, i], y_proba[:, i])
                ap = float(average_precision_score(y_bin[:, i], y_proba[:, i]))
                pr_curves[cls] = {
                    "ap": round(ap, 4),
                    "points": _downsample_curve(rec_c, prec_c, max_points=35),
                }

            result["roc_auc_macro"] = round(roc_auc_ovr_macro, 4)
            result["roc_auc_weighted"] = round(roc_auc_ovr_weighted, 4)
            result["log_loss"] = round(ll, 4)
            result["brier_score"] = round(brier, 4)
            result["roc_curves"] = roc_curves
            result["pr_curves"] = pr_curves
        except Exception as exc:
            result["calibration_note"] = f"ROC/PR computation skipped: {exc}"

    return result
