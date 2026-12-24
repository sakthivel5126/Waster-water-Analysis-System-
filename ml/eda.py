"""Comprehensive Exploratory Data Analysis (EDA) for Data-Melbourne_F.csv.

Generates:
- data/processed/eda_insights.json (consumed by FastAPI & React Dataset Insights page)
- data/processed/melbourne_cleaned.csv (cleaned snapshot with WQI & Water_Quality)
- data/templates/sample_wastewater_template.csv (for Batch CSV Analysis downloads)
- data/processed/charts/*.png (matplotlib/seaborn visualizations)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from ml.config import (
    CHARTS_DIR,
    CLASS_LABELS,
    DATA_PROCESSED_DIR,
    DATA_RAW_PATH,
    INPUT_FEATURES,
    MODEL_FEATURES,
    REFERENCE_LIMITS,
    TEMPLATES_DIR,
)
from ml.feature_engineering import compute_derived_features
from ml.preprocessing import (
    MelbourneZeroFixer,
    compute_sha256,
    load_raw_dataset,
    rename_and_select_columns,
)
from ml.wqi import calculate_wqi_scalar, classify_wqi


def _iqr_outlier_summary(series: pd.Series) -> dict[str, Any]:
    q1 = float(series.quantile(0.25))
    q3 = float(series.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outliers = series[(series < lower) | (series > upper)]
    return {
        "q1": round(q1, 3),
        "median": round(float(series.median()), 3),
        "q3": round(q3, 3),
        "iqr": round(iqr, 3),
        "lower_fence": round(lower, 3),
        "upper_fence": round(upper, 3),
        "min": round(float(series.min()), 3),
        "max": round(float(series.max()), 3),
        "outlier_count": int(len(outliers)),
        "outlier_pct": round(float(len(outliers) / max(len(series), 1) * 100), 2),
    }


def _histogram_bins(series: pd.Series, bins: int = 16) -> list[dict[str, Any]]:
    counts, edges = np.histogram(series.dropna().to_numpy(dtype=float), bins=bins)
    out = []
    for i in range(len(counts)):
        out.append(
            {
                "range": f"{edges[i]:.1f}–{edges[i+1]:.1f}",
                "low": round(float(edges[i]), 3),
                "high": round(float(edges[i + 1]), 3),
                "count": int(counts[i]),
            }
        )
    return out


def generate_charts(df_raw: pd.DataFrame, df_full: pd.DataFrame, out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="deep")
    saved: list[str] = []

    # 1. Missing-value heatmap
    fig, ax = plt.subplots(figsize=(10, 4))
    sns.heatmap(df_raw.isna(), cbar=False, yticklabels=False, cmap="Blues", ax=ax)
    ax.set_title("Missing-Value Heatmap (Raw Reference Dataset)")
    plt.tight_layout()
    p = out_dir / "missing_values_heatmap.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    saved.append(p.name)

    # 2. Correlation heatmap
    corr_cols = MODEL_FEATURES + ["WQI"]
    corr = df_full[corr_cols].corr()
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, square=True, ax=ax)
    ax.set_title("Parameter & WQI Correlation Heatmap")
    plt.tight_layout()
    p = out_dir / "correlation_heatmap.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    saved.append(p.name)

    # 3. Histograms
    fig, axes = plt.subplots(3, 4, figsize=(14, 9))
    for ax, col in zip(axes.flatten(), MODEL_FEATURES + ["WQI"]):
        sns.histplot(df_full[col], bins=24, kde=True, color="#2563eb", ax=ax)
        ax.set_title(col, fontsize=10, fontweight="bold")
        ax.set_xlabel("")
    plt.suptitle("Parameter Distributions (Cleaned Reference Dataset)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    p = out_dir / "parameter_histograms.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    saved.append(p.name)

    # 4. Box plots
    fig, axes = plt.subplots(2, 4, figsize=(14, 6.5))
    for ax, col in zip(axes.flatten(), INPUT_FEATURES + ["WQI"]):
        sns.boxplot(x="Water_Quality", y=col, data=df_full, order=CLASS_LABELS, hue="Water_Quality", legend=False, palette={"Good": "#16a34a", "Moderate": "#d97706", "Poor": "#dc2626"}, ax=ax)
        ax.set_title(col, fontsize=10, fontweight="bold")
        ax.set_xlabel("")
    plt.suptitle("Parameter Distributions by Water Quality Category", fontsize=13, fontweight="bold")
    plt.tight_layout()
    p = out_dir / "parameter_boxplots.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    saved.append(p.name)

    # 5. Class distribution
    fig, ax = plt.subplots(figsize=(6, 4))
    counts = df_full["Water_Quality"].value_counts().reindex(CLASS_LABELS)
    bars = ax.bar(counts.index, counts.values, color=["#16a34a", "#d97706", "#dc2626"])
    for bar, v in zip(bars, counts.values):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 10, str(int(v)), ha="center", fontweight="bold")
    ax.set_title("Water Quality Class Distribution")
    ax.set_ylabel("Sample Count")
    plt.tight_layout()
    p = out_dir / "class_distribution.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    saved.append(p.name)

    # 6. Scatter plot: BOD vs COD coloured by quality
    fig, ax = plt.subplots(figsize=(7, 5))
    sns.scatterplot(
        data=df_full,
        x="BOD",
        y="COD",
        hue="Water_Quality",
        hue_order=CLASS_LABELS,
        palette={"Good": "#16a34a", "Moderate": "#d97706", "Poor": "#dc2626"},
        alpha=0.7,
        ax=ax,
    )
    ax.set_title("BOD vs COD by Water Quality Category")
    plt.tight_layout()
    p = out_dir / "scatter_bod_cod.png"
    fig.savefig(p, dpi=130)
    plt.close(fig)
    saved.append(p.name)

    return saved


def run_eda() -> dict[str, Any]:
    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)

    df_raw = load_raw_dataset(DATA_RAW_PATH)
    df_selected = rename_and_select_columns(df_raw)

    # Build cleaned preview (note: full-dataset fixer is used ONLY for descriptive EDA,
    # NEVER inside model training/CV where it is fit strictly on training folds.)
    fixer = MelbourneZeroFixer()
    fixer.fit(df_selected)
    df_clean_inputs = fixer.transform(df_selected)
    df_features = compute_derived_features(df_clean_inputs)

    df_full = df_features.copy()
    df_full["year"] = df_selected["year"].values
    df_full["month"] = df_selected["month"].values
    df_full["day"] = df_selected["day"].values
    df_full["WQI"] = [calculate_wqi_scalar(row) for row in df_full.to_dict(orient="records")]
    df_full["Water_Quality"] = df_full["WQI"].apply(classify_wqi)

    # Save cleaned snapshot & sample CSV template
    df_full.to_csv(DATA_PROCESSED_DIR / "melbourne_cleaned.csv", index=False)
    sample_rows = df_clean_inputs.head(10).round(3)
    sample_rows.to_csv(TEMPLATES_DIR / "sample_wastewater_template.csv", index=False)

    # Raw diagnostics
    missing_by_col = {col: int(cnt) for col, cnt in df_raw.isna().sum().items()}
    zeros_in_selected = {
        col: int((df_selected[col] == 0).sum())
        for col in INPUT_FEATURES
    }
    duplicate_rows = int(df_raw.duplicated().sum())
    invalid_cod_lt_bod = int((df_clean_inputs["COD"] < df_clean_inputs["BOD"]).sum())

    # Summary statistics for all model features + WQI
    numeric_stats: dict[str, dict[str, Any]] = {}
    outliers: dict[str, dict[str, Any]] = {}
    histograms: dict[str, list[dict[str, Any]]] = {}
    for col in MODEL_FEATURES + ["WQI"]:
        s = df_full[col]
        numeric_stats[col] = {
            "count": int(s.count()),
            "mean": round(float(s.mean()), 3),
            "median": round(float(s.median()), 3),
            "std": round(float(s.std(ddof=1)), 3),
            "min": round(float(s.min()), 3),
            "max": round(float(s.max()), 3),
            "q25": round(float(s.quantile(0.25)), 3),
            "q75": round(float(s.quantile(0.75)), 3),
        }
        outliers[col] = _iqr_outlier_summary(s)
        histograms[col] = _histogram_bins(s, bins=16)

    # Correlation matrix
    corr_cols = MODEL_FEATURES + ["WQI"]
    corr_matrix = df_full[corr_cols].corr().round(3)
    correlation_records = {
        "columns": corr_cols,
        "matrix": corr_matrix.values.tolist(),
    }

    # Class distribution
    class_counts = df_full["Water_Quality"].value_counts().reindex(CLASS_LABELS, fill_value=0)
    class_dist = [
        {
            "category": cls,
            "count": int(class_counts[cls]),
            "percentage": round(float(class_counts[cls] / len(df_full) * 100), 2),
        }
        for cls in CLASS_LABELS
    ]

    # Grouped means by quality class
    grouped_means = {}
    for cls in CLASS_LABELS:
        sub = df_full[df_full["Water_Quality"] == cls]
        grouped_means[cls] = {
            col: round(float(sub[col].mean()), 3) if len(sub) > 0 else 0.0
            for col in INPUT_FEATURES + ["DO_mg_L", "COD_BOD_ratio", "WQI"]
        }

    # Sample scatter points (every 3rd row to keep JSON crisp for interactive frontend)
    scatter_sample = df_full.iloc[::3][["BOD", "COD", "Ammonia", "Nitrate_TN", "Temperature", "DO_mg_L", "WQI", "Water_Quality"]].round(2).to_dict(orient="records")

    # Date range
    dates = pd.to_datetime(df_selected[["year", "month", "day"]], errors="coerce")
    date_min = dates.min().strftime("%Y-%m-%d") if pd.notna(dates.min()) else "Unknown"
    date_max = dates.max().strftime("%Y-%m-%d") if pd.notna(dates.max()) else "Unknown"

    # Generate static PNG charts
    chart_files = generate_charts(df_raw, df_full, CHARTS_DIR)

    # Raw column metadata
    raw_columns = [
        {
            "name": col,
            "dtype": str(df_raw[col].dtype),
            "missing": int(df_raw[col].isna().sum()),
            "zero_count": int((df_raw[col] == 0).sum()) if pd.api.types.is_numeric_dtype(df_raw[col]) else 0,
            "used_in_model": col in {"T", "BOD", "COD", "TN", "Am", "avg_inflow", "avg_outflow"},
        }
        for col in df_raw.columns
    ]

    insights: dict[str, Any] = {
        "dataset_name": "Data-Melbourne_F.csv",
        "sha256": compute_sha256(DATA_RAW_PATH),
        "dimensions": {"rows": int(df_raw.shape[0]), "raw_columns": int(df_raw.shape[1]), "model_features": len(MODEL_FEATURES)},
        "date_range": {"start": date_min, "end": date_max},
        "missing_values_total": int(df_raw.isna().sum().sum()),
        "missing_by_column": missing_by_col,
        "zero_values_in_inputs": zeros_in_selected,
        "duplicate_rows": duplicate_rows,
        "invalid_observations": {"cod_lower_than_bod": invalid_cod_lt_bod},
        "raw_columns": raw_columns,
        "numeric_stats": numeric_stats,
        "outliers": outliers,
        "histograms": histograms,
        "correlation": correlation_records,
        "class_distribution": class_dist,
        "class_imbalance_ratio": round(float(class_counts.max() / max(class_counts.min(), 1)), 2),
        "grouped_means": grouped_means,
        "reference_limits": REFERENCE_LIMITS,
        "scatter_sample": scatter_sample,
        "generated_charts": chart_files,
    }

    (DATA_PROCESSED_DIR / "eda_insights.json").write_text(json.dumps(insights, indent=2), encoding="utf-8")
    print(f"EDA complete: {df_raw.shape[0]} rows, {df_raw.shape[1]} cols, {len(chart_files)} charts generated.")
    return insights


if __name__ == "__main__":
    run_eda()
