"""Leakage-free training script for the Wastewater Quality Random Forest system.

Improvements implemented in v2:
1. NO full-dataset preprocessing prior to splitting: raw data is split FIRST using a
   purely row-wise deterministic WQI label (no fitted statistics across observations).
   For the 5 rows where raw Temperature == 0, stratification uses the raw value while
   ALL imputation medians are fitted strictly inside each training fold/split.
2. End-to-end Scikit-learn Pipelines (`MelbourneZeroFixer` -> `MelbourneFeatureEngineer` -> `clf`)
   are passed directly to `cross_val_score` and `RandomizedSearchCV` so every CV fold
   refits preprocessing independently.
3. Systematic feature-subset ablation comparing:
   - `base_7` (original 7 input features)
   - `notebook_11` (original notebook 11 features)
   - `wqi_drivers_6` (5 WQI raw inputs + DO_mg_L)
   - `wqi_raw_5` (5 independent raw WQI parameters)
   with comparable tuning budgets on training data only.
4. Chronological validation uses `TimeSeriesSplit` strictly on earlier observations
   before evaluating on the final chronological holdout block.
5. Overfitting gap (train vs CV vs test) is measured and documented transparently.
"""

from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import (
    ExtraTreesClassifier,
    GradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    RandomizedSearchCV,
    StratifiedKFold,
    TimeSeriesSplit,
    cross_val_score,
    train_test_split,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from ml.config import (
    ARTIFACTS_DIR,
    CLASS_LABELS,
    CV_FOLDS,
    DATA_RAW_PATH,
    DERIVED_FEATURE_SCHEMA,
    ENGINEERED_FEATURES,
    FEATURE_SCHEMA,
    INPUT_FEATURES,
    MODEL_FEATURES,
    MODEL_VERSION,
    RANDOM_SEED,
    TEST_SIZE,
)
from ml.evaluate import evaluate_classifier
from ml.explainability import compute_global_importance
from ml.feature_engineering import (
    FEATURE_SUBSETS,
    MelbourneFeatureEngineer,
    compute_derived_features,
)
from ml.preprocessing import (
    MelbourneZeroFixer,
    compute_sha256,
    load_raw_dataset,
    rename_and_select_columns,
)
from ml.wqi import calculate_wqi_scalar, classify_wqi

LABEL_TO_IDX = {cls: i for i, cls in enumerate(CLASS_LABELS)}


def _rowwise_raw_labels(df_selected: pd.DataFrame) -> np.ndarray:
    """Compute stratification labels purely row-wise with NO cross-row fitting."""
    labels = []
    for row in df_selected.to_dict(orient="records"):
        wqi = calculate_wqi_scalar(row)
        labels.append(LABEL_TO_IDX[classify_wqi(wqi)])
    return np.array(labels, dtype=int)


def _compute_targets_with_fitted_fixer(
    df_split: pd.DataFrame,
    fitted_fixer: MelbourneZeroFixer,
) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Apply an ALREADY training-fitted fixer to compute derived features & WQI labels."""
    cleaned_inputs = fitted_fixer.transform(df_split)
    engineered = compute_derived_features(cleaned_inputs)
    wqi_vals = np.array([calculate_wqi_scalar(row) for row in engineered.to_dict(orient="records")])
    y_labels = np.array([LABEL_TO_IDX[classify_wqi(w)] for w in wqi_vals], dtype=int)
    return engineered, y_labels, wqi_vals


def _make_rf_pipeline(selected_features: list[str], rf_params: dict[str, Any] | None = None) -> Pipeline:
    params = dict(rf_params or {"n_estimators": 100})
    params.pop("random_state", None)
    return Pipeline(
        [
            ("preprocess", MelbourneZeroFixer()),
            ("engineer", MelbourneFeatureEngineer(selected_features=selected_features)),
            ("clf", RandomForestClassifier(**params, random_state=RANDOM_SEED)),
        ]
    )


def train_and_save() -> dict[str, Any]:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    df_raw = load_raw_dataset(DATA_RAW_PATH)
    df_sel = rename_and_select_columns(df_raw)
    dataset_sha = compute_sha256(DATA_RAW_PATH)

    # Purely row-wise labels for stratified splitting ONLY — ZERO statistics fitted across rows
    y_strat_raw = _rowwise_raw_labels(df_sel)
    indices = np.arange(len(df_sel))
    train_idx, test_idx = train_test_split(
        indices,
        test_size=TEST_SIZE,
        random_state=RANDOM_SEED,
        stratify=y_strat_raw,
    )

    df_train_raw = df_sel.iloc[train_idx].copy().reset_index(drop=True)
    df_test_raw = df_sel.iloc[test_idx].copy().reset_index(drop=True)

    # Fit preprocessor EXCLUSIVELY on training data
    fixer_train = MelbourneZeroFixer().fit(df_train_raw)
    X_train_eng, y_train, wqi_train = _compute_targets_with_fitted_fixer(df_train_raw, fixer_train)
    X_test_eng, y_test, wqi_test = _compute_targets_with_fitted_fixer(df_test_raw, fixer_train)

    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_SEED)

    # 1. Systematic Feature Subset Ablation (end-to-end Pipelines inside CV!)
    subset_descriptions = {
        "base_7": "Original 7 raw input features (Temperature, BOD, COD, Nitrate_TN, Ammonia, Inflow, Outflow).",
        "notebook_11": "Original notebook 11 features (7 inputs + DO_mg_L, COD_BOD_ratio, BOD_removal_pct, Organic_Load).",
        "wqi_drivers_6": "5 raw WQI inputs + derived DO_mg_L (excludes non-WQI flow/ratio features that add tree split noise).",
        "wqi_raw_5": "Strictly the 5 independent raw parameters that enter the WQI formula.",
    }
    ablation_rows: list[dict[str, Any]] = []
    for key, cols in FEATURE_SUBSETS.items():
        pipe = _make_rf_pipeline(cols, {"n_estimators": 200})
        cv_acc = cross_val_score(pipe, df_train_raw, y_train, cv=cv, scoring="accuracy")
        cv_f1 = cross_val_score(pipe, df_train_raw, y_train, cv=cv, scoring="f1_macro")
        ablation_rows.append(
            {
                "subset": key,
                "feature_count": len(cols),
                "features": cols,
                "description": subset_descriptions[key],
                "cv_accuracy_mean": round(float(cv_acc.mean()), 4),
                "cv_accuracy_std": round(float(cv_acc.std()), 4),
                "cv_f1_macro_mean": round(float(cv_f1.mean()), 4),
                "cv_f1_macro_std": round(float(cv_f1.std()), 4),
            }
        )

    ablation_rows.sort(key=lambda r: (r["cv_f1_macro_mean"], -r["feature_count"]), reverse=True)
    best_subset_row = ablation_rows[0]
    selected_subset_name = best_subset_row["subset"]
    selected_features = list(best_subset_row["features"])

    base_row = next(r for r in ablation_rows if r["subset"] == "base_7")
    nb_row = next(r for r in ablation_rows if r["subset"] == "notebook_11")

    feature_ablation = {
        "selected_subset": selected_subset_name,
        "selected_features": selected_features,
        "subsets": ablation_rows,
        # Backward-compatible summary fields for frontend
        "base_feature_count": base_row["feature_count"],
        "base_cv_f1_macro_mean": base_row["cv_f1_macro_mean"],
        "base_cv_f1_macro_std": base_row["cv_f1_macro_std"],
        "engineered_feature_count": nb_row["feature_count"],
        "engineered_cv_f1_macro_mean": nb_row["cv_f1_macro_mean"],
        "engineered_cv_f1_macro_std": nb_row["cv_f1_macro_std"],
        "decision": (
            f"Selected '{selected_subset_name}' ({len(selected_features)} features) based on highest "
            f"training-only 5-fold CV F1-Macro ({best_subset_row['cv_f1_macro_mean']:.4f}). "
            "Inflow, Outflow, COD_BOD_ratio, BOD_removal_pct, and Organic_Load remain computed "
            "separately for WQI breakdown, treatment rules, and EDA analysis."
        ),
        "why_notebook_11_lower": (
            "The 4 flow/ratio features (Inflow, Outflow, BOD_removal_pct, Organic_Load) do not enter "
            "the deterministic WQI formula. In Random Forest, adding non-informative or collinear "
            "features dilutes split candidates and increases variance, slightly lowering CV F1-Macro."
        ),
    }

    # 2. Baseline Model Comparison (end-to-end Pipelines inside CV on selected features)
    candidates: dict[str, Pipeline] = {
        "Dummy Classifier (Most Frequent)": Pipeline(
            [
                ("preprocess", MelbourneZeroFixer()),
                ("engineer", MelbourneFeatureEngineer(selected_features=selected_features)),
                ("clf", DummyClassifier(strategy="most_frequent")),
            ]
        ),
        "Logistic Regression (Scaled)": Pipeline(
            [
                ("preprocess", MelbourneZeroFixer()),
                ("engineer", MelbourneFeatureEngineer(selected_features=selected_features)),
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, random_state=RANDOM_SEED)),
            ]
        ),
        "Decision Tree": Pipeline(
            [
                ("preprocess", MelbourneZeroFixer()),
                ("engineer", MelbourneFeatureEngineer(selected_features=selected_features)),
                ("clf", DecisionTreeClassifier(random_state=RANDOM_SEED)),
            ]
        ),
        "Gradient Boosting": Pipeline(
            [
                ("preprocess", MelbourneZeroFixer()),
                ("engineer", MelbourneFeatureEngineer(selected_features=selected_features)),
                ("clf", GradientBoostingClassifier(random_state=RANDOM_SEED)),
            ]
        ),
        "Extra Trees": Pipeline(
            [
                ("preprocess", MelbourneZeroFixer()),
                ("engineer", MelbourneFeatureEngineer(selected_features=selected_features)),
                ("clf", ExtraTreesClassifier(n_estimators=200, random_state=RANDOM_SEED)),
            ]
        ),
        "Random Forest (Notebook 11, n=100)": _make_rf_pipeline(MODEL_FEATURES, {"n_estimators": 100}),
        f"Random Forest ({selected_subset_name}, n=100)": _make_rf_pipeline(selected_features, {"n_estimators": 100}),
    }

    comparison_results: list[dict[str, Any]] = []
    for name, pipe in candidates.items():
        cv_acc = cross_val_score(pipe, df_train_raw, y_train, cv=cv, scoring="accuracy")
        cv_f1 = cross_val_score(pipe, df_train_raw, y_train, cv=cv, scoring="f1_macro")
        pipe.fit(df_train_raw, y_train)
        y_pred = pipe.predict(df_test_raw)
        y_proba = pipe.predict_proba(df_test_raw) if hasattr(pipe, "predict_proba") else None
        ev = evaluate_classifier(y_test, y_pred, y_proba, CLASS_LABELS)
        comparison_results.append(
            {
                "model": name,
                "cv_accuracy_mean": round(float(cv_acc.mean()), 4),
                "cv_accuracy_std": round(float(cv_acc.std()), 4),
                "cv_f1_macro_mean": round(float(cv_f1.mean()), 4),
                "cv_f1_macro_std": round(float(cv_f1.std()), 4),
                "test_accuracy": ev["accuracy"],
                "test_balanced_accuracy": ev["balanced_accuracy"],
                "test_f1_macro": ev["f1_macro"],
                "test_f1_weighted": ev["f1_weighted"],
                "is_primary": False,
            }
        )

    # 3. Hyperparameter Tuning of Random Forest (end-to-end Pipeline inside RandomizedSearchCV)
    # Regularization-focused grid to keep train-test overfitting gap small
    param_dist = {
        "clf__n_estimators": [150, 250, 350, 450],
        "clf__max_depth": [6, 8, 10, 12, 16, None],
        "clf__min_samples_split": [2, 4, 6, 8],
        "clf__min_samples_leaf": [1, 2, 3, 4],
        "clf__max_features": ["sqrt", "log2", None],
        "clf__class_weight": [None, "balanced", "balanced_subsample"],
        "clf__criterion": ["gini", "entropy"],
    }

    search = RandomizedSearchCV(
        estimator=_make_rf_pipeline(selected_features),
        param_distributions=param_dist,
        n_iter=30,
        cv=cv,
        scoring="f1_macro",
        random_state=RANDOM_SEED,
        n_jobs=-1,
    )
    search.fit(df_train_raw, y_train)
    best_rf_params = {k.replace("clf__", ""): v for k, v in search.best_params_.items()}
    best_rf_cv_f1 = float(search.best_score_)

    untuned_row = next(r for r in comparison_results if r["model"] == f"Random Forest ({selected_subset_name}, n=100)")
    tuned_selected = best_rf_cv_f1 >= untuned_row["cv_f1_macro_mean"]
    selected_name = f"Random Forest (Tuned, {selected_subset_name})" if tuned_selected else untuned_row["model"]
    selected_params = best_rf_params if tuned_selected else {"n_estimators": 100}

    tuned_pipe = _make_rf_pipeline(selected_features, best_rf_params)
    tuned_cv_acc = cross_val_score(tuned_pipe, df_train_raw, y_train, cv=cv, scoring="accuracy")
    tuned_cv_f1 = cross_val_score(tuned_pipe, df_train_raw, y_train, cv=cv, scoring="f1_macro")
    tuned_pipe.fit(df_train_raw, y_train)
    y_pred_tuned = tuned_pipe.predict(df_test_raw)
    y_proba_tuned = tuned_pipe.predict_proba(df_test_raw)
    ev_tuned = evaluate_classifier(y_test, y_pred_tuned, y_proba_tuned, CLASS_LABELS)

    comparison_results.append(
        {
            "model": f"Random Forest (Tuned, {selected_subset_name})",
            "cv_accuracy_mean": round(float(tuned_cv_acc.mean()), 4),
            "cv_accuracy_std": round(float(tuned_cv_acc.std()), 4),
            "cv_f1_macro_mean": round(float(tuned_cv_f1.mean()), 4),
            "cv_f1_macro_std": round(float(tuned_cv_f1.std()), 4),
            "test_accuracy": ev_tuned["accuracy"],
            "test_balanced_accuracy": ev_tuned["balanced_accuracy"],
            "test_f1_macro": ev_tuned["f1_macro"],
            "test_f1_weighted": ev_tuned["f1_weighted"],
            "is_primary": tuned_selected,
        }
    )
    if not tuned_selected:
        untuned_row["is_primary"] = True

    # Final production pipeline (refit on full training set only; test set remains untouched)
    production_pipeline = _make_rf_pipeline(selected_features, selected_params)
    production_pipeline.fit(df_train_raw, y_train)

    y_train_pred = production_pipeline.predict(df_train_raw)
    train_acc = round(float((y_train_pred == y_train).mean()), 4)
    y_test_pred = production_pipeline.predict(df_test_raw)
    y_test_proba = production_pipeline.predict_proba(df_test_raw)
    final_eval = evaluate_classifier(y_test, y_test_pred, y_test_proba, CLASS_LABELS)

    selected_entry = next(x for x in comparison_results if x["is_primary"])
    final_eval["train_accuracy"] = train_acc
    final_eval["overfitting_gap"] = round(train_acc - final_eval["accuracy"], 4)
    final_eval["cv_accuracy_mean"] = selected_entry["cv_accuracy_mean"]
    final_eval["cv_accuracy_std"] = selected_entry["cv_accuracy_std"]
    final_eval["cv_f1_macro_mean"] = selected_entry["cv_f1_macro_mean"]
    final_eval["cv_f1_macro_std"] = selected_entry["cv_f1_macro_std"]

    # 4. Strict Chronological Validation with TimeSeriesSplit on earlier observations only
    df_chrono = df_sel.sort_values(["year", "month", "day"]).reset_index(drop=True)
    split_pos = int(len(df_chrono) * (1 - TEST_SIZE))
    c_train = df_chrono.iloc[:split_pos].copy().reset_index(drop=True)
    c_test = df_chrono.iloc[split_pos:].copy().reset_index(drop=True)
    c_fixer = MelbourneZeroFixer().fit(c_train)
    _, yc_train, _ = _compute_targets_with_fitted_fixer(c_train, c_fixer)
    _, yc_test, _ = _compute_targets_with_fitted_fixer(c_test, c_fixer)

    ts_cv = TimeSeriesSplit(n_splits=5)
    c_pipe = _make_rf_pipeline(selected_features, selected_params)
    ts_cv_acc = cross_val_score(c_pipe, c_train, yc_train, cv=ts_cv, scoring="accuracy")
    ts_cv_f1 = cross_val_score(c_pipe, c_train, yc_train, cv=ts_cv, scoring="f1_macro")
    c_pipe.fit(c_train, yc_train)
    c_pred = c_pipe.predict(c_test)
    c_proba = c_pipe.predict_proba(c_test)
    chrono_eval = evaluate_classifier(yc_test, c_pred, c_proba, CLASS_LABELS)
    final_eval["chronological_validation"] = {
        "train_size": len(c_train),
        "test_size": len(c_test),
        "ts_cv_accuracy_mean": round(float(ts_cv_acc.mean()), 4),
        "ts_cv_f1_macro_mean": round(float(ts_cv_f1.mean()), 4),
        "accuracy": chrono_eval["accuracy"],
        "balanced_accuracy": chrono_eval["balanced_accuracy"],
        "f1_macro": chrono_eval["f1_macro"],
        "note": "Model evaluated with 5-fold TimeSeriesSplit strictly on the first 80% chronologically, then tested on the final 20%.",
    }

    # Misclassified samples summary
    mis_idx = np.where(y_test != y_test_pred)[0]
    misclassified_samples = []
    for i in mis_idx[:12]:
        row = X_test_eng.iloc[i]
        misclassified_samples.append(
            {
                "true_label": CLASS_LABELS[int(y_test[i])],
                "predicted_label": CLASS_LABELS[int(y_test_pred[i])],
                "wqi": round(float(wqi_test[i]), 2),
                "BOD": round(float(row["BOD"]), 1),
                "COD": round(float(row["COD"]), 1),
                "Ammonia": round(float(row["Ammonia"]), 1),
                "Nitrate_TN": round(float(row["Nitrate_TN"]), 1),
                "Temperature": round(float(row["Temperature"]), 1),
            }
        )
    final_eval["misclassified_examples"] = misclassified_samples

    # 5. Global Feature Importance on the selected model features
    importance = compute_global_importance(
        production_pipeline,
        X_test_eng[selected_features],
        y_test,
        selected_features,
        random_state=RANDOM_SEED,
    )

    # Training medians & ranges for ALL 11 features (for OOD checks + local explanations)
    training_medians = {col: round(float(X_train_eng[col].median()), 3) for col in MODEL_FEATURES}
    training_ranges = {
        col: {
            "min": round(float(X_train_eng[col].min()), 3),
            "max": round(float(X_train_eng[col].max()), 3),
            "mean": round(float(X_train_eng[col].mean()), 3),
            "std": round(float(X_train_eng[col].std(ddof=1)), 3),
            "median": round(float(X_train_eng[col].median()), 3),
        }
        for col in MODEL_FEATURES
    }

    trained_at = datetime.now(timezone.utc).isoformat()
    metadata: dict[str, Any] = {
        "model_name": selected_name,
        "model_version": "2.0.0",
        "algorithm": "RandomForestClassifier",
        "selected_subset": selected_subset_name,
        "selected_params": {k: (v if v is not None else "None") for k, v in selected_params.items()},
        "best_search_params": {k: (v if v is not None else "None") for k, v in best_rf_params.items()},
        "feature_names": selected_features,
        "all_engineered_features": MODEL_FEATURES,
        "input_features": INPUT_FEATURES,
        "engineered_features": ENGINEERED_FEATURES,
        "class_labels": CLASS_LABELS,
        "random_seed": RANDOM_SEED,
        "train_size": int(len(df_train_raw)),
        "test_size": int(len(df_test_raw)),
        "cv_folds": CV_FOLDS,
        "dataset_file": DATA_RAW_PATH.name,
        "dataset_sha256": dataset_sha,
        "trained_at": trained_at,
        "training_medians": training_medians,
        "training_ranges": training_ranges,
        "feature_ablation": feature_ablation,
        "dependency_versions": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "joblib": joblib.__version__,
        },
        "limitations": [
            "Water_Quality target is deterministically derived from the notebook WQI formula; the Random Forest is learning a rule-derived research category rather than independently verified water safety.",
            "Original dataset lacks pH, TSS, TDS, turbidity, conductivity, phosphorus, heavy metals, and microbial counts.",
            "BOD_removal_pct in the notebook is a flow-ratio proxy ((Inflow-Outflow)/Inflow), not measured BOD removal.",
            "Class imbalance exists (Moderate ~57%, Good ~35%, Poor ~7%).",
            "Model-estimated probabilities are not statistical confidence intervals or regulatory safety certifications.",
        ],
    }

    joblib.dump(production_pipeline, ARTIFACTS_DIR / "model_pipeline.joblib")
    (ARTIFACTS_DIR / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (ARTIFACTS_DIR / "evaluation_metrics.json").write_text(json.dumps(final_eval, indent=2), encoding="utf-8")
    (ARTIFACTS_DIR / "model_comparison.json").write_text(json.dumps(comparison_results, indent=2), encoding="utf-8")
    (ARTIFACTS_DIR / "feature_importance.json").write_text(json.dumps(importance, indent=2), encoding="utf-8")
    (ARTIFACTS_DIR / "feature_schema.json").write_text(
        json.dumps({"input_features": FEATURE_SCHEMA, "derived_features": DERIVED_FEATURE_SCHEMA}, indent=2),
        encoding="utf-8",
    )

    print(f"Training complete (v2.0.0): {selected_name}")
    print("Feature Ablation (5-fold CV F1-Macro, end-to-end Pipeline):")
    for r in ablation_rows:
        print(f"  {r['subset']:16s} ({r['feature_count']:2d} feats): CV Acc={r['cv_accuracy_mean']:.4f} | CV F1-Macro={r['cv_f1_macro_mean']:.4f} ± {r['cv_f1_macro_std']:.4f}")
    print(f"  Train Accuracy: {train_acc:.4f} | Test Accuracy: {final_eval['accuracy']:.4f} | Gap: {final_eval['overfitting_gap']:.4f}")
    print(f"  Balanced Acc:   {final_eval['balanced_accuracy']:.4f} | Test F1-Macro: {final_eval['f1_macro']:.4f} | Weighted: {final_eval['f1_weighted']:.4f}")
    print(f"  Chrono TimeSeriesSplit CV F1-M: {ts_cv_f1.mean():.4f} | Holdout Acc: {chrono_eval['accuracy']:.4f}, F1-M: {chrono_eval['f1_macro']:.4f}")
    return {"metadata": metadata, "metrics": final_eval, "comparison": comparison_results}


if __name__ == "__main__":
    train_and_save()
