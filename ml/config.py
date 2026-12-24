"""Central configuration and machine-readable feature schema."""

from __future__ import annotations

from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW_PATH = PROJECT_ROOT / "Data-Melbourne_F.csv"
NOTEBOOK_PATH = PROJECT_ROOT / "WTP_Preprocessing_FINAL.ipynb"
DATA_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CHARTS_DIR = DATA_PROCESSED_DIR / "charts"
TEMPLATES_DIR = PROJECT_ROOT / "data" / "templates"
ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"

PROTECTED_FILES = {
    "WTP_Preprocessing_FINAL.ipynb": "DE9D41BBC3C9AE52A260BF0A40E236C4CFD61F55980D340164DCC05E014FB5BA",
    "Data-Melbourne_F.csv": "F073D6A5A0C3AA9DB486BA7C5EE52ACE058A70791C97F72890C9D46C07EB7B6D",
}

RANDOM_SEED = 42
TEST_SIZE = 0.2
CV_FOLDS = 5
MODEL_VERSION = "1.0.0"

# Mapping from raw Data-Melbourne_F.csv columns to clean internal names (from notebook Cell 4)
RAW_COLUMN_MAP = {
    "year": "year",
    "month": "month",
    "day": "day",
    "T": "Temperature",
    "BOD": "BOD",
    "COD": "COD",
    "TN": "Nitrate_TN",
    "Am": "Ammonia",
    "avg_inflow": "Inflow",
    "avg_outflow": "Outflow",
}

# Primary input features required from users / CSV uploads
INPUT_FEATURES = [
    "Temperature",
    "BOD",
    "COD",
    "Nitrate_TN",
    "Ammonia",
    "Inflow",
    "Outflow",
]

# Derived features engineered in the original notebook (Cell 12)
ENGINEERED_FEATURES = [
    "DO_mg_L",
    "COD_BOD_ratio",
    "BOD_removal_pct",
    "Organic_Load",
]

# Complete feature list in exact model order
MODEL_FEATURES = INPUT_FEATURES + ENGINEERED_FEATURES

# Fixed canonical class order
CLASS_LABELS = ["Good", "Moderate", "Poor"]

# WQI thresholds from original notebook (Cell 24)
WQI_THRESHOLDS = {
    "Good": 75.0,
    "Moderate": 55.0,
    "Poor": 0.0,
}

# WQI weights from original notebook (Cell 20)
WQI_WEIGHTS = {
    "DO_mg_L": 0.20,
    "BOD": 0.20,
    "COD": 0.15,
    "Nitrate_TN": 0.15,
    "Ammonia": 0.20,
    "Temperature": 0.10,
}

# Reference safe limits shown in original notebook Visualization 1 (Cell 17)
# Explicitly labelled as dataset-specific research reference thresholds.
REFERENCE_LIMITS = {
    "BOD": 300.0,
    "COD": 700.0,
    "Nitrate_TN": 50.0,
    "Ammonia": 20.0,
    "DO_mg_L": 5.0,
}

# Machine-readable feature schema shared by backend and frontend
FEATURE_SCHEMA: list[dict[str, Any]] = [
    {
        "name": "Temperature",
        "label": "Temperature",
        "description": "Ambient/wastewater mean temperature recorded at the Melbourne WTP.",
        "dtype": "float",
        "unit": "°C",
        "source_column": "T",
        "is_derived": False,
        "required": True,
        "formula": None,
        "reason_for_inclusion": "Affects dissolved oxygen saturation and biological treatment kinetics; included in WQI (weight 0.10).",
        "min_value": -5.0,
        "max_value": 55.0,
        "default_value": 18.0,
        "missing_value_strategy": "Replace zero or missing values with training-set monthly median (or overall median if month unavailable).",
        "reference_note": "Optimal biological reference in notebook WQI: 22 °C.",
    },
    {
        "name": "BOD",
        "label": "Biochemical Oxygen Demand (BOD)",
        "description": "Measure of biodegradable organic matter consumed by microorganisms.",
        "dtype": "float",
        "unit": "mg/L",
        "source_column": "BOD",
        "is_derived": False,
        "required": True,
        "formula": None,
        "reason_for_inclusion": "Primary organic pollution indicator; drives biological treatment rules and WQI (weight 0.20).",
        "min_value": 1.0,
        "max_value": 5000.0,
        "default_value": 380.0,
        "missing_value_strategy": "Replace zero/missing with COD / 2 when COD is present; else training-set median.",
        "reference_note": "Notebook research reference limit: 300 mg/L (raw influent WTP scale).",
    },
    {
        "name": "COD",
        "label": "Chemical Oxygen Demand (COD)",
        "description": "Total chemically oxidizable organic and inorganic matter.",
        "dtype": "float",
        "unit": "mg/L",
        "source_column": "COD",
        "is_derived": False,
        "required": True,
        "formula": None,
        "reason_for_inclusion": "Measures total oxygen demand including non-biodegradable organics; used in WQI (weight 0.15).",
        "min_value": 1.0,
        "max_value": 10000.0,
        "default_value": 800.0,
        "missing_value_strategy": "Replace zero/missing with BOD * 2 when BOD is present; else training-set median.",
        "reference_note": "Notebook research reference limit: 700 mg/L (raw influent WTP scale).",
    },
    {
        "name": "Nitrate_TN",
        "label": "Total Nitrogen (TN / Nitrate)",
        "description": "Total nitrogen concentration (raw dataset column TN; labeled Nitrate_TN in notebook).",
        "dtype": "float",
        "unit": "mg/L",
        "source_column": "TN",
        "is_derived": False,
        "required": True,
        "formula": None,
        "reason_for_inclusion": "Key nutrient driving eutrophication risk and ion-exchange/denitrification rules; WQI weight 0.15.",
        "min_value": 0.1,
        "max_value": 500.0,
        "default_value": 60.0,
        "missing_value_strategy": "Replace zero/missing with training-set monthly median (or overall median).",
        "reference_note": "Notebook research reference limit: 50 mg/L.",
    },
    {
        "name": "Ammonia",
        "label": "Ammonia (Am)",
        "description": "Ammonia concentration in influent wastewater.",
        "dtype": "float",
        "unit": "mg/L",
        "source_column": "Am",
        "is_derived": False,
        "required": True,
        "formula": None,
        "reason_for_inclusion": "Toxic to aquatic life and drives nitrification/stripping treatment rules; WQI weight 0.20.",
        "min_value": 0.1,
        "max_value": 300.0,
        "default_value": 35.0,
        "missing_value_strategy": "Replace zero/missing with Nitrate_TN * 0.15 when TN is present; else training-set median.",
        "reference_note": "Notebook research reference limit: 20 mg/L.",
    },
    {
        "name": "Inflow",
        "label": "Average Inflow",
        "description": "Average daily wastewater inflow rate entering the plant.",
        "dtype": "float",
        "unit": "ML/day (dataset scale)",
        "source_column": "avg_inflow",
        "is_derived": False,
        "required": True,
        "formula": None,
        "reason_for_inclusion": "Used to calculate Organic_Load and flow-based removal proxy.",
        "min_value": 0.01,
        "max_value": 100.0,
        "default_value": 3.5,
        "missing_value_strategy": "Replace missing/non-positive with training-set median.",
        "reference_note": "Dataset units are unlabelled in raw CSV; values range roughly 1.0–15.0.",
    },
    {
        "name": "Outflow",
        "label": "Average Outflow",
        "description": "Average daily treated effluent outflow rate leaving the plant.",
        "dtype": "float",
        "unit": "ML/day (dataset scale)",
        "source_column": "avg_outflow",
        "is_derived": False,
        "required": True,
        "formula": None,
        "reason_for_inclusion": "Used to calculate the notebook's flow-ratio BOD_removal_pct proxy.",
        "min_value": 0.01,
        "max_value": 100.0,
        "default_value": 3.0,
        "missing_value_strategy": "Replace missing/non-positive with training-set median.",
        "reference_note": "Dataset units are unlabelled in raw CSV; values range roughly 0.0–8.0.",
    },
]

DERIVED_FEATURE_SCHEMA: list[dict[str, Any]] = [
    {
        "name": "DO_mg_L",
        "label": "Dissolved Oxygen (Estimated)",
        "description": "Temperature-derived dissolved oxygen saturation estimate.",
        "dtype": "float",
        "unit": "mg/L",
        "source_column": "Temperature",
        "is_derived": True,
        "formula": "468 / (31.6 + Temperature)",
        "reason_for_inclusion": "Directly used in notebook WQI calculation (weight 0.20) as an oxygen saturation proxy.",
    },
    {
        "name": "COD_BOD_ratio",
        "label": "COD / BOD Ratio",
        "description": "Biodegradability indicator comparing chemical to biochemical oxygen demand.",
        "dtype": "float",
        "unit": "ratio",
        "source_column": "COD, BOD",
        "is_derived": True,
        "formula": "COD / BOD",
        "reason_for_inclusion": "Distinguishes biodegradable vs recalcitrant organic loads; used in chemical oxidation rules (>2.5).",
    },
    {
        "name": "BOD_removal_pct",
        "label": "Flow-Based Removal Proxy",
        "description": "Notebook proxy defined as percentage difference between inflow and outflow clipped to [0, 100].",
        "dtype": "float",
        "unit": "%",
        "source_column": "Inflow, Outflow",
        "is_derived": True,
        "formula": "clip((1 - Outflow / Inflow) * 100, 0, 100)",
        "reason_for_inclusion": "Retained from original notebook; mathematically a flow retention proxy rather than measured BOD removal.",
    },
    {
        "name": "Organic_Load",
        "label": "Organic Load Index",
        "description": "Product of BOD concentration and daily inflow volume.",
        "dtype": "float",
        "unit": "BOD × flow",
        "source_column": "BOD, Inflow",
        "is_derived": True,
        "formula": "BOD * Inflow",
        "reason_for_inclusion": "Captures total mass loading rate entering biological treatment units.",
    },
]
