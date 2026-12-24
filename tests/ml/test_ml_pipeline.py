"""Automated tests for ML preprocessing, feature engineering, WQI, treatment, and prediction."""

from __future__ import annotations

import pandas as pd
import pytest

from ml.config import INPUT_FEATURES, MODEL_FEATURES, PROTECTED_FILES, PROJECT_ROOT
from ml.feature_engineering import compute_derived_features
from ml.predict import predict_sample
from ml.preprocessing import MelbourneZeroFixer, compute_sha256, validate_input_record
from ml.treatment import recommend_treatment
from ml.wqi import calculate_wqi_breakdown, classify_wqi, estimate_do_mg_l


def test_protected_files_untouched():
    for filename, expected_sha in PROTECTED_FILES.items():
        path = PROJECT_ROOT / filename
        assert path.exists(), f"Protected file missing: {filename}"
        assert compute_sha256(path) == expected_sha, f"SHA-256 mismatch for {filename}"


def test_wqi_calculation_matches_notebook_formula():
    # Notebook row 0: T=19.3, BOD=365, COD=730, TN=60.378, Am=27 -> DO=9.19, WQI=83.65, Good
    do_val = estimate_do_mg_l(19.3)
    assert do_val == 9.19
    res = calculate_wqi_breakdown(
        temperature=19.3,
        bod=365.0,
        cod=730.0,
        nitrate_tn=60.378,
        ammonia=27.0,
        do_mg_l=do_val,
    )
    assert abs(res["wqi"] - 83.65) < 0.05
    assert res["category"] == "Good"
    assert classify_wqi(75.0) == "Good"
    assert classify_wqi(55.0) == "Moderate"
    assert classify_wqi(54.99) == "Poor"


def test_zero_fixer_no_leakage_on_test_split():
    train = pd.DataFrame(
        [
            {"month": 1, "Temperature": 20.0, "BOD": 300.0, "COD": 600.0, "Nitrate_TN": 50.0, "Ammonia": 20.0, "Inflow": 3.0, "Outflow": 2.5},
            {"month": 1, "Temperature": 22.0, "BOD": 400.0, "COD": 800.0, "Nitrate_TN": 60.0, "Ammonia": 30.0, "Inflow": 3.5, "Outflow": 3.0},
        ]
    )
    test = pd.DataFrame(
        [
            {"month": 1, "Temperature": 0.0, "BOD": 0.0, "COD": 700.0, "Nitrate_TN": 0.0, "Ammonia": 0.0, "Inflow": 3.2, "Outflow": 2.8},
        ]
    )
    fixer = MelbourneZeroFixer().fit(train)
    out = fixer.transform(test)
    assert list(out.columns) == INPUT_FEATURES
    assert out["Temperature"].iloc[0] == 21.0  # training median only
    assert out["BOD"].iloc[0] == 350.0  # COD / 2
    assert out["Nitrate_TN"].iloc[0] == 55.0  # training median only
    assert out["Ammonia"].iloc[0] == round(55.0 * 0.15, 2)


def test_feature_engineering_ordering():
    df = pd.DataFrame(
        [{"Temperature": 20.0, "BOD": 350.0, "COD": 700.0, "Nitrate_TN": 60.0, "Ammonia": 30.0, "Inflow": 4.0, "Outflow": 3.0}]
    )
    eng = compute_derived_features(df)
    assert list(eng.columns) == MODEL_FEATURES
    assert eng["COD_BOD_ratio"].iloc[0] == 2.0
    assert eng["BOD_removal_pct"].iloc[0] == 25.0
    assert eng["Organic_Load"].iloc[0] == 1400.0


def test_validation_rejects_invalid_input():
    with pytest.raises(ValueError, match="outside scientifically valid range"):
        validate_input_record(
            {"Temperature": 20, "BOD": -5, "COD": 700, "Nitrate_TN": 55, "Ammonia": 25, "Inflow": 3.5, "Outflow": 3.0}
        )
    with pytest.raises(ValueError, match="Missing required parameter"):
        validate_input_record({"Temperature": 20})


def test_treatment_engine_poor_high_load():
    rec = recommend_treatment(
        quality_category="Poor",
        bod=550.0,
        cod=1150.0,
        ammonia=48.0,
        nitrate_tn=75.0,
        do_mg_l=4.5,
        cod_bod_ratio=2.8,
    )
    names = [s["name"] for s in rec["steps"]]
    assert "Extended Aeration / Activated Sludge" in names
    assert "Chemical Oxidation (Ozone / H2O2)" in names
    assert "Reverse Osmosis (RO)" in names
    assert "Mechanical Aeration" in names
    assert "do not certify" in rec["disclaimer"].lower()


def test_predict_sample_consistency():
    sample = {
        "Temperature": 19.3,
        "BOD": 365.0,
        "COD": 730.0,
        "Nitrate_TN": 60.378,
        "Ammonia": 27.0,
        "Inflow": 2.589,
        "Outflow": 2.941,
    }
    res1 = predict_sample(sample)
    res2 = predict_sample(sample)
    assert res1["predicted_category"] == res2["predicted_category"]
    assert res1["wqi"]["wqi"] == res2["wqi"]["wqi"]
    assert abs(sum(res1["class_probabilities"].values()) - 1.0) < 0.01
