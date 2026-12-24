"""Model explainability helpers: impurity importance, permutation importance, and local contributions."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.pipeline import Pipeline


def compute_global_importance(
    pipeline: Pipeline,
    X_test_transformed: pd.DataFrame,
    y_test: np.ndarray,
    feature_names: list[str],
    random_state: int = 42,
) -> dict[str, Any]:
    """Compute Random Forest impurity-based and permutation feature importance."""
    clf = pipeline.named_steps["clf"]
    gini_importances = clf.feature_importances_

    perm = permutation_importance(
        clf,
        X_test_transformed,
        y_test,
        n_repeats=15,
        random_state=random_state,
        scoring="f1_macro",
    )

    items = []
    for idx, feat in enumerate(feature_names):
        items.append(
            {
                "feature": feat,
                "gini_importance": round(float(gini_importances[idx]), 4),
                "permutation_importance_mean": round(float(perm.importances_mean[idx]), 4),
                "permutation_importance_std": round(float(perm.importances_std[idx]), 4),
            }
        )

    items.sort(key=lambda x: x["gini_importance"], reverse=True)
    for rank, item in enumerate(items, start=1):
        item["rank"] = rank

    return {
        "features": items,
        "scoring_metric": "f1_macro",
        "interpretation_note": (
            "Feature importance reflects how strongly the Random Forest relies on each parameter "
            "for classification. It does NOT establish physical causation. Note that Temperature, "
            "BOD, COD, Nitrate_TN, Ammonia, and DO_mg_L directly enter the rule-based WQI formula."
        ),
    }


def explain_single_prediction(
    pipeline: Pipeline,
    features_df: pd.DataFrame,
    feature_names: list[str],
    baseline_medians: dict[str, float],
    predicted_class_idx: int,
    predicted_proba: np.ndarray,
) -> list[dict[str, Any]]:
    """Compute fast perturbation-based local feature contributions for a single sample.

    Measures the change in the predicted class's estimated probability when each feature
    is replaced with its training-set median. Fast, dependency-free, and exact for the
    loaded Random Forest pipeline.
    """
    clf = pipeline.named_steps["clf"]
    base_prob = float(predicted_proba[predicted_class_idx])
    contributions: list[dict[str, Any]] = []

    for feat in feature_names:
        if feat not in features_df.columns or feat not in baseline_medians:
            continue
        perturbed = features_df.copy()
        perturbed[feat] = float(baseline_medians[feat])
        pert_prob = float(clf.predict_proba(perturbed)[0][predicted_class_idx])
        delta = round(base_prob - pert_prob, 4)
        contributions.append(
            {
                "feature": feat,
                "value": round(float(features_df[feat].iloc[0]), 3),
                "baseline_median": round(float(baseline_medians[feat]), 3),
                "probability_impact": delta,
                "direction": "increases_likelihood" if delta > 0.005 else ("decreases_likelihood" if delta < -0.005 else "neutral"),
            }
        )

    contributions.sort(key=lambda x: abs(x["probability_impact"]), reverse=True)
    return contributions
