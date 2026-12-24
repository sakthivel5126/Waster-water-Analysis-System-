"""Production prediction service loading saved Joblib artifacts (no retraining)."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.config import ARTIFACTS_DIR, CLASS_LABELS, MODEL_FEATURES
from ml.explainability import explain_single_prediction
from ml.feature_engineering import compute_derived_features
from ml.preprocessing import validate_input_record
from ml.treatment import recommend_treatment
from ml.wqi import calculate_wqi_breakdown


class ModelArtifacts:
    """Container holding the loaded production pipeline and metadata."""

    def __init__(self) -> None:
        pipeline_path = ARTIFACTS_DIR / "model_pipeline.joblib"
        meta_path = ARTIFACTS_DIR / "model_metadata.json"
        if not pipeline_path.exists() or not meta_path.exists():
            raise FileNotFoundError(
                "Model artifacts not found. Run `python -m ml.train` to generate them."
            )
        self.pipeline = joblib.load(pipeline_path)
        self.metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        self.class_labels: list[str] = self.metadata.get("class_labels", CLASS_LABELS)
        self.feature_names: list[str] = self.metadata.get("feature_names", MODEL_FEATURES)
        self.training_medians: dict[str, float] = self.metadata.get("training_medians", {})
        self.model_version: str = self.metadata.get("model_version", "2.0.0")
        self.model_name: str = self.metadata.get("model_name", "Random Forest")


@lru_cache(maxsize=1)
def get_artifacts() -> ModelArtifacts:
    return ModelArtifacts()


def reload_artifacts() -> ModelArtifacts:
    get_artifacts.cache_clear()
    return get_artifacts()


def predict_sample(raw_input: dict[str, Any]) -> dict[str, Any]:
    """Validate, preprocess, run ML + deterministic WQI + explanations + treatment rules."""
    artifacts = get_artifacts()
    cleaned, warnings = validate_input_record(raw_input)

    fixer = artifacts.pipeline.named_steps["preprocess"]
    warnings.extend(fixer.check_ood_warnings(cleaned))

    df_in = pd.DataFrame([cleaned])
    df_preprocessed = fixer.transform(df_in)

    # Compute ALL 11 features for WQI breakdown, treatment rules, and UI display
    df_all_engineered = compute_derived_features(df_preprocessed)
    # Feed only the selected model feature subset to the Random Forest classifier
    df_model_input = df_all_engineered[artifacts.feature_names]

    clf = artifacts.pipeline.named_steps["clf"]
    proba = clf.predict_proba(df_model_input)[0]
    pred_idx = int(np.argmax(proba))
    predicted_category = artifacts.class_labels[pred_idx]

    probabilities = {
        cls: round(float(proba[i]), 4) for i, cls in enumerate(artifacts.class_labels)
    }

    engineered_row = df_all_engineered.iloc[0].to_dict()
    engineered_features = {k: round(float(v), 3) for k, v in engineered_row.items() if k not in cleaned}

    # Separate deterministic WQI computation
    wqi_result = calculate_wqi_breakdown(
        temperature=engineered_row["Temperature"],
        bod=engineered_row["BOD"],
        cod=engineered_row["COD"],
        nitrate_tn=engineered_row["Nitrate_TN"],
        ammonia=engineered_row["Ammonia"],
        do_mg_l=engineered_row["DO_mg_L"],
    )

    disagreement_note = None
    if predicted_category != wqi_result["category"]:
        disagreement_note = (
            f"Note: The Random Forest predicted '{predicted_category}' while the deterministic "
            f"WQI formula ({wqi_result['wqi']}) classifies this sample as '{wqi_result['category']}'. "
            "This typically happens near class boundaries (WQI ≈ 55 or 75) where tree splits "
            "approximate the continuous weighted formula."
        )
        warnings.append(disagreement_note)

    # Local feature contribution explanation on the exact model input features
    local_contributions = explain_single_prediction(
        pipeline=artifacts.pipeline,
        features_df=df_model_input,
        feature_names=artifacts.feature_names,
        baseline_medians=artifacts.training_medians,
        predicted_class_idx=pred_idx,
        predicted_proba=proba,
    )

    treatment = recommend_treatment(
        quality_category=predicted_category,
        bod=engineered_row["BOD"],
        cod=engineered_row["COD"],
        ammonia=engineered_row["Ammonia"],
        nitrate_tn=engineered_row["Nitrate_TN"],
        do_mg_l=engineered_row["DO_mg_L"],
        cod_bod_ratio=engineered_row["COD_BOD_ratio"],
    )

    return {
        "input_parameters": {k: round(float(v), 3) for k, v in cleaned.items()},
        "engineered_features": engineered_features,
        "predicted_category": predicted_category,
        "class_probabilities": probabilities,
        "probability_disclaimer": "Model-estimated Random Forest class probabilities — not guaranteed confidence or water safety certification.",
        "wqi": wqi_result,
        "disagreement": disagreement_note is not None,
        "disagreement_note": disagreement_note,
        "influential_features": local_contributions,
        "treatment": treatment,
        "validation_warnings": warnings,
        "model_version": artifacts.model_version,
        "model_name": artifacts.model_name,
    }
