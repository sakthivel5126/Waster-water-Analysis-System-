"""Feature engineering module matching `WTP_Preprocessing_FINAL.ipynb` (Cell 12)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from ml.config import ENGINEERED_FEATURES, INPUT_FEATURES, MODEL_FEATURES

# Named feature subsets for systematic leakage-free ablation
FEATURE_SUBSETS: dict[str, list[str]] = {
    "base_7": list(INPUT_FEATURES),
    "notebook_11": list(MODEL_FEATURES),
    "wqi_drivers_6": ["Temperature", "BOD", "COD", "Nitrate_TN", "Ammonia", "DO_mg_L"],
    "wqi_raw_5": ["Temperature", "BOD", "COD", "Nitrate_TN", "Ammonia"],
}


def compute_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute the 4 derived wastewater features from cleaned input columns."""
    out = df[INPUT_FEATURES].copy()

    # Saturated Dissolved Oxygen approximation (notebook Cell 12)
    out["DO_mg_L"] = (468.0 / (31.6 + out["Temperature"])).round(2)

    # Biodegradability ratio COD / BOD
    bod_safe = out["BOD"].replace(0, np.nan)
    out["COD_BOD_ratio"] = (out["COD"] / bod_safe).fillna(0.0).round(3)

    # Flow-based proxy labelled BOD_removal_pct in notebook
    inflow_safe = out["Inflow"].replace(0, np.nan)
    out["BOD_removal_pct"] = (
        ((1.0 - out["Outflow"] / inflow_safe) * 100.0).fillna(0.0).clip(0.0, 100.0).round(2)
    )

    # Organic mass load proxy
    out["Organic_Load"] = (out["BOD"] * out["Inflow"]).round(2)

    return out[MODEL_FEATURES]


class MelbourneFeatureEngineer(BaseEstimator, TransformerMixin):
    """Scikit-learn transformer adding derived features and selecting a feature subset."""

    def __init__(self, selected_features: list[str] | None = None) -> None:
        self.selected_features = selected_features

    def fit(self, X: pd.DataFrame, y: Any = None) -> "MelbourneFeatureEngineer":
        self.feature_names_out_ = (
            list(self.selected_features) if self.selected_features is not None else list(MODEL_FEATURES)
        )
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        if not isinstance(X, pd.DataFrame):
            X = pd.DataFrame(X, columns=INPUT_FEATURES)
        full = compute_derived_features(X)
        cols = self.selected_features if self.selected_features is not None else MODEL_FEATURES
        return full[cols]

    def get_feature_names_out(self, input_features: Any = None) -> np.ndarray:
        cols = self.selected_features if self.selected_features is not None else MODEL_FEATURES
        return np.array(cols, dtype=object)


def get_feature_order(include_engineered: bool = True) -> list[str]:
    return list(MODEL_FEATURES if include_engineered else INPUT_FEATURES)


def describe_engineered_features() -> list[dict[str, str]]:
    return [
        {
            "name": "DO_mg_L",
            "formula": "468 / (31.6 + Temperature)",
            "unit": "mg/L",
            "note": "Empirical temperature-based dissolved oxygen saturation estimate (used directly in WQI).",
        },
        {
            "name": "COD_BOD_ratio",
            "formula": "COD / BOD",
            "unit": "ratio",
            "note": "Indicator of biodegradability; values > 2.5 trigger chemical oxidation rule in Poor class.",
        },
        {
            "name": "BOD_removal_pct",
            "formula": "clip((1 - Outflow / Inflow) * 100, 0, 100)",
            "unit": "%",
            "note": "Flow-ratio proxy from original notebook; not a direct measurement of BOD removal.",
        },
        {
            "name": "Organic_Load",
            "formula": "BOD * Inflow",
            "unit": "BOD × flow",
            "note": "Mass-loading proxy combining organic concentration with daily inflow.",
        },
    ]
