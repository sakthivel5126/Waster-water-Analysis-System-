"""Deterministic Water Quality Index (WQI) module.

Faithfully implements the active WQI methodology from Cell 20 and Cell 24 of
`WTP_Preprocessing_FINAL.ipynb`. Kept intentionally separate from the Random
Forest classifier so that deterministic rule evaluation and ML inference remain
transparent and auditable.
"""

from __future__ import annotations

from typing import Any

from ml.config import WQI_THRESHOLDS, WQI_WEIGHTS


def estimate_do_mg_l(temperature: float) -> float:
    """Estimate saturated Dissolved Oxygen (mg/L) from temperature (°C).

    Formula from notebook Cell 12: DO = 468 / (31.6 + T).
    """
    denom = 31.6 + float(temperature)
    if denom <= 0:
        return 0.0
    return round(468.0 / denom, 2)


def classify_wqi(wqi: float) -> str:
    """Classify WQI score into Good / Moderate / Poor (notebook Cell 24)."""
    if wqi >= WQI_THRESHOLDS["Good"]:
        return "Good"
    if wqi >= WQI_THRESHOLDS["Moderate"]:
        return "Moderate"
    return "Poor"


def get_wqi_color(category: str) -> str:
    """Return UI colour hex code for a WQI category."""
    return {
        "Good": "#16a34a",
        "Moderate": "#d97706",
        "Poor": "#dc2626",
    }.get(category, "#64748b")


def _clip_0_100(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def calculate_wqi_breakdown(
    temperature: float,
    bod: float,
    cod: float,
    nitrate_tn: float,
    ammonia: float,
    do_mg_l: float | None = None,
) -> dict[str, Any]:
    """Calculate WQI and per-parameter contribution breakdown.

    Uses the exact Cell 20 formula:
    - do_score = clip((DO_mg_L / 10) * 100, 0, 100), weight 0.20
    - bod_score = clip(100 - ((BOD - 300) / (600 - 300)) * 100, 0, 100), weight 0.20
    - cod_score = clip(100 - ((COD - 700) / (1200 - 700)) * 100, 0, 100), weight 0.15
    - tn_score = clip(100 - ((Nitrate_TN - 50) / (80 - 50)) * 100, 0, 100), weight 0.15
    - ammonia_score = clip(100 - ((Ammonia - 20) / (60 - 20)) * 100, 0, 100), weight 0.20
    - temp_score = clip(100 - abs(Temperature - 22) * 3, 0, 100), weight 0.10
    """
    do_val = estimate_do_mg_l(temperature) if do_mg_l is None else float(do_mg_l)

    raw_scores = {
        "DO_mg_L": _clip_0_100((do_val / 10.0) * 100.0),
        "BOD": _clip_0_100(100.0 - ((float(bod) - 300.0) / (600.0 - 300.0)) * 100.0),
        "COD": _clip_0_100(100.0 - ((float(cod) - 700.0) / (1200.0 - 700.0)) * 100.0),
        "Nitrate_TN": _clip_0_100(100.0 - ((float(nitrate_tn) - 50.0) / (80.0 - 50.0)) * 100.0),
        "Ammonia": _clip_0_100(100.0 - ((float(ammonia) - 20.0) / (60.0 - 20.0)) * 100.0),
        "Temperature": _clip_0_100(100.0 - abs(float(temperature) - 22.0) * 3.0),
    }

    contributions: list[dict[str, Any]] = []
    wqi_total = 0.0

    display_meta = {
        "DO_mg_L": ("Dissolved Oxygen (est.)", do_val, "mg/L", "Higher is better (target ≥ 10 mg/L)"),
        "BOD": ("BOD", float(bod), "mg/L", "Dataset range 300–600 mg/L"),
        "COD": ("COD", float(cod), "mg/L", "Dataset range 700–1200 mg/L"),
        "Nitrate_TN": ("Total Nitrogen (TN)", float(nitrate_tn), "mg/L", "Dataset range 50–80 mg/L"),
        "Ammonia": ("Ammonia", float(ammonia), "mg/L", "Dataset range 20–60 mg/L"),
        "Temperature": ("Temperature", float(temperature), "°C", "Optimal reference 22 °C"),
    }

    for key, weight in WQI_WEIGHTS.items():
        sub_score = round(raw_scores[key], 2)
        weighted = round(sub_score * weight, 2)
        wqi_total += raw_scores[key] * weight
        label, value, unit, note = display_meta[key]
        contributions.append(
            {
                "parameter": key,
                "label": label,
                "value": round(value, 3),
                "unit": unit,
                "sub_score": sub_score,
                "weight": weight,
                "weighted_contribution": weighted,
                "reference_note": note,
            }
        )

    wqi_score = round(wqi_total, 2)
    category = classify_wqi(wqi_score)

    return {
        "wqi": wqi_score,
        "category": category,
        "color": get_wqi_color(category),
        "scale_boundaries": [
            {"category": "Poor", "min": 0, "max": 54.99, "color": "#dc2626"},
            {"category": "Moderate", "min": 55, "max": 74.99, "color": "#d97706"},
            {"category": "Good", "min": 75, "max": 100, "color": "#16a34a"},
        ],
        "contributions": contributions,
        "methodology_note": (
            "Dataset-specific research WQI extracted from WTP_Preprocessing_FINAL.ipynb (Cell 20). "
            "Sub-scores are normalized to 0–100 using Melbourne WTP dataset ranges rather than "
            "regulatory drinking-water standards. Do not treat this index as a statutory compliance certification."
        ),
    }


def calculate_wqi_scalar(row: dict[str, Any]) -> float:
    """Return just the rounded WQI float for dataframe/batch usage."""
    return calculate_wqi_breakdown(
        temperature=row["Temperature"],
        bod=row["BOD"],
        cod=row["COD"],
        nitrate_tn=row["Nitrate_TN"],
        ammonia=row["Ammonia"],
        do_mg_l=row.get("DO_mg_L"),
    )["wqi"]
