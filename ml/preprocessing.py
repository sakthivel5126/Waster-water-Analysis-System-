"""Leakage-free preprocessing pipeline for the Melbourne wastewater dataset.

Extracts the domain zero-fixing rules from `WTP_Preprocessing_FINAL.ipynb`
(Cells 4, 6–10) into a Scikit-learn compatible transformer that fits all
dataset-derived statistics (monthly and global medians) strictly on training data.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from ml.config import (
    DATA_RAW_PATH,
    FEATURE_SCHEMA,
    INPUT_FEATURES,
    RAW_COLUMN_MAP,
)


def compute_sha256(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest().upper()


def load_raw_dataset(path: Path = DATA_RAW_PATH) -> pd.DataFrame:
    """Load the original Data-Melbourne_F.csv without modifying it."""
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")
    return pd.read_csv(path)


def rename_and_select_columns(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Select key columns and rename to clean names (notebook Cell 4)."""
    missing = [c for c in RAW_COLUMN_MAP if c not in df_raw.columns]
    if missing:
        raise ValueError(f"Raw dataset missing expected columns: {missing}")
    df = df_raw[list(RAW_COLUMN_MAP.keys())].copy()
    df = df.rename(columns=RAW_COLUMN_MAP)
    return df


def validate_input_record(record: dict[str, Any]) -> tuple[dict[str, float], list[str]]:
    """Validate a single user-supplied wastewater sample against FEATURE_SCHEMA.

    Returns cleaned numeric dict and list of warnings (raises ValueError on hard errors).
    """
    cleaned: dict[str, float] = {}
    warnings: list[str] = []

    for spec in FEATURE_SCHEMA:
        name = spec["name"]
        raw_val = record.get(name)
        if raw_val is None or raw_val == "":
            if spec["required"]:
                raise ValueError(f"Missing required parameter: {name}")
            continue
        try:
            val = float(raw_val)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid numeric value for {name}: {raw_val!r}") from exc

        if not np.isfinite(val):
            raise ValueError(f"Non-finite value for {name}: {raw_val!r}")

        min_v = float(spec["min_value"])
        max_v = float(spec["max_value"])
        if val < min_v or val > max_v:
            raise ValueError(
                f"{name} = {val} is outside scientifically valid range [{min_v}, {max_v}] {spec['unit']}."
            )
        cleaned[name] = val

    # Logical cross-field warning (COD is typically >= BOD in wastewater)
    if cleaned["COD"] < cleaned["BOD"]:
        warnings.append(
            f"COD ({cleaned['COD']:.1f} mg/L) is lower than BOD ({cleaned['BOD']:.1f} mg/L); "
            "this is unusual in municipal wastewater and may indicate a measurement error."
        )
    if cleaned["Outflow"] > cleaned["Inflow"] * 1.5:
        warnings.append(
            f"Outflow ({cleaned['Outflow']:.2f}) significantly exceeds Inflow ({cleaned['Inflow']:.2f}); "
            "BOD_removal_pct proxy will be clipped to 0%."
        )

    return cleaned, warnings


class MelbourneZeroFixer(BaseEstimator, TransformerMixin):
    """Scikit-learn transformer implementing notebook zero-imputation without leakage.

    Fits monthly and overall non-zero medians exclusively on training data.
    Accepts either a DataFrame containing INPUT_FEATURES (and optional `month`)
    or a raw renamed DataFrame.
    """

    def __init__(self, round_digits: int = 2) -> None:
        self.round_digits = round_digits

    def fit(self, X: pd.DataFrame, y: Any = None) -> "MelbourneZeroFixer":
        df = self._to_dataframe(X)
        self.global_medians_: dict[str, float] = {}
        self.monthly_medians_: dict[str, dict[int, float]] = {}

        for col in INPUT_FEATURES:
            series = pd.to_numeric(df[col], errors="coerce")
            valid = series[(series.notna()) & (series != 0)]
            self.global_medians_[col] = float(valid.median()) if len(valid) > 0 else 0.0

        if "month" in df.columns:
            for col in ("Temperature", "Nitrate_TN"):
                series = pd.to_numeric(df[col], errors="coerce")
                month_map: dict[int, float] = {}
                for m in sorted(df["month"].dropna().unique()):
                    m_int = int(m)
                    valid_m = series[(df["month"] == m) & series.notna() & (series != 0)]
                    if len(valid_m) > 0:
                        month_map[m_int] = float(valid_m.median())
                    else:
                        month_map[m_int] = self.global_medians_[col]
                self.monthly_medians_[col] = month_map
        else:
            self.monthly_medians_ = {"Temperature": {}, "Nitrate_TN": {}}

        self.training_ranges_: dict[str, dict[str, float]] = {}
        for col in INPUT_FEATURES:
            series = pd.to_numeric(df[col], errors="coerce")
            valid = series[(series.notna()) & (series != 0)]
            if len(valid) > 0:
                self.training_ranges_[col] = {
                    "min": float(valid.min()),
                    "max": float(valid.max()),
                    "p01": float(valid.quantile(0.01)),
                    "p99": float(valid.quantile(0.99)),
                    "mean": float(valid.mean()),
                    "std": float(valid.std(ddof=1)) if len(valid) > 1 else 0.0,
                    "median": float(valid.median()),
                }

        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = self._to_dataframe(X).copy()
        for col in INPUT_FEATURES:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        has_month = "month" in df.columns

        # 1. Temperature zeros / missing -> monthly median (training-fitted)
        temp_mask = df["Temperature"].isna() | (df["Temperature"] == 0)
        if temp_mask.any():
            if has_month and self.monthly_medians_.get("Temperature"):
                df.loc[temp_mask, "Temperature"] = (
                    df.loc[temp_mask, "month"]
                    .map(lambda m: self.monthly_medians_["Temperature"].get(int(m), self.global_medians_["Temperature"]) if pd.notna(m) else self.global_medians_["Temperature"])
                    .round(1)
                )
            else:
                df.loc[temp_mask, "Temperature"] = round(self.global_medians_["Temperature"], 1)

        # 2. BOD zeros / missing -> COD / 2 (notebook Cell 7)
        bod_mask = df["BOD"].isna() | (df["BOD"] == 0)
        if bod_mask.any():
            cod_valid = df.loc[bod_mask, "COD"].notna() & (df.loc[bod_mask, "COD"] != 0)
            idx_from_cod = df.loc[bod_mask].index[cod_valid]
            idx_fallback = df.loc[bod_mask].index[~cod_valid]
            if len(idx_from_cod) > 0:
                df.loc[idx_from_cod, "BOD"] = (df.loc[idx_from_cod, "COD"] / 2.0).round(self.round_digits)
            if len(idx_fallback) > 0:
                df.loc[idx_fallback, "BOD"] = round(self.global_medians_["BOD"], self.round_digits)

        # 3. COD zeros / missing -> BOD * 2 (notebook Cell 8)
        cod_mask = df["COD"].isna() | (df["COD"] == 0)
        if cod_mask.any():
            bod_valid = df.loc[cod_mask, "BOD"].notna() & (df.loc[cod_mask, "BOD"] != 0)
            idx_from_bod = df.loc[cod_mask].index[bod_valid]
            idx_fallback = df.loc[cod_mask].index[~bod_valid]
            if len(idx_from_bod) > 0:
                df.loc[idx_from_bod, "COD"] = (df.loc[idx_from_bod, "BOD"] * 2.0).round(self.round_digits)
            if len(idx_fallback) > 0:
                df.loc[idx_fallback, "COD"] = round(self.global_medians_["COD"], self.round_digits)

        # 4. Nitrate_TN zeros / missing -> monthly median (training-fitted)
        tn_mask = df["Nitrate_TN"].isna() | (df["Nitrate_TN"] == 0)
        if tn_mask.any():
            if has_month and self.monthly_medians_.get("Nitrate_TN"):
                df.loc[tn_mask, "Nitrate_TN"] = (
                    df.loc[tn_mask, "month"]
                    .map(lambda m: self.monthly_medians_["Nitrate_TN"].get(int(m), self.global_medians_["Nitrate_TN"]) if pd.notna(m) else self.global_medians_["Nitrate_TN"])
                    .round(self.round_digits)
                )
            else:
                df.loc[tn_mask, "Nitrate_TN"] = round(self.global_medians_["Nitrate_TN"], self.round_digits)

        # 5. Ammonia zeros / missing -> Nitrate_TN * 0.15 (notebook Cell 10)
        am_mask = df["Ammonia"].isna() | (df["Ammonia"] == 0)
        if am_mask.any():
            df.loc[am_mask, "Ammonia"] = (df.loc[am_mask, "Nitrate_TN"] * 0.15).round(self.round_digits)

        # 6. Flow columns missing/non-positive -> training-fitted median
        for flow_col in ("Inflow", "Outflow"):
            f_mask = df[flow_col].isna() | (df[flow_col] <= 0)
            if f_mask.any():
                df.loc[f_mask, flow_col] = round(self.global_medians_[flow_col], 3)

        return df[INPUT_FEATURES]

    @staticmethod
    def _to_dataframe(X: pd.DataFrame) -> pd.DataFrame:
        if isinstance(X, pd.DataFrame):
            return X
        return pd.DataFrame(X, columns=INPUT_FEATURES)

    def check_ood_warnings(self, record: dict[str, float]) -> list[str]:
        """Flag inputs outside the observed training-set [min, max] range."""
        warnings: list[str] = []
        if not hasattr(self, "training_ranges_"):
            return warnings
        for col in INPUT_FEATURES:
            if col not in record or col not in self.training_ranges_:
                continue
            r = self.training_ranges_[col]
            v = float(record[col])
            if v < r["min"] or v > r["max"]:
                warnings.append(
                    f"Out-of-training-distribution: {col} = {v:.2f} is outside the training range "
                    f"[{r['min']:.2f}, {r['max']:.2f}]. Model estimates may be less reliable."
                )
        return warnings
