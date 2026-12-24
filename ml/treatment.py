"""Rule-based wastewater treatment and potential reuse recommendation engine.

Directly adapts the decision rules from `suggest_wtp_process` in
`WTP_Preprocessing_FINAL.ipynb` (Cell 37) into structured, auditable JSON.
Explicitly avoids claiming drinking-water safety or regulatory compliance.
"""

from __future__ import annotations

from typing import Any

SAFETY_DISCLAIMER = (
    "These recommendations are research-grade decision-support outputs derived from the "
    "Melbourne wastewater dataset rules and Random Forest predictions. They do NOT certify "
    "water as safe for potable use, human contact, or regulatory discharge compliance. "
    "Site-specific laboratory verification (including pathogens, pH, TSS, TDS, heavy metals, "
    "and turbidity, which are absent from this dataset) is required before any reuse."
)


def recommend_treatment(
    quality_category: str,
    bod: float,
    cod: float,
    ammonia: float,
    nitrate_tn: float,
    do_mg_l: float,
    cod_bod_ratio: float | None = None,
) -> dict[str, Any]:
    """Generate structured treatment steps and potential reuse guidance."""
    if cod_bod_ratio is None:
        cod_bod_ratio = round(cod / bod, 3) if bod > 0 else 0.0

    steps: list[dict[str, Any]] = []
    seq = 1

    def add_step(
        name: str,
        purpose: str,
        trigger: str,
        stage_type: str,
        elevated: bool = False,
        reference: str = "WTP_Preprocessing_FINAL.ipynb (Cell 37)",
    ) -> None:
        nonlocal seq
        steps.append(
            {
                "step_number": seq,
                "name": name,
                "purpose": purpose,
                "trigger_condition": trigger,
                "stage_type": stage_type,
                "is_elevated_risk": elevated,
                "reference": reference,
                "limitations": "Parameter sizing requires pilot testing, flow variability data, and site engineering review.",
            }
        )
        seq += 1

    reuse_options: list[dict[str, Any]] = []

    if quality_category == "Good":
        add_step(
            "Screening",
            "Remove large debris, plastics, and floating solids.",
            "Baseline primary step for all quality classes.",
            "Preliminary",
        )
        add_step(
            "Sand Filtration",
            "Remove fine suspended particles and residual turbidity.",
            "Baseline step for Good WQI class.",
            "Tertiary / Filtration",
        )
        if bod > 300:
            add_step(
                "Biological Aeration",
                "Reduce residual biodegradable organic load.",
                f"BOD = {bod:.1f} mg/L (> 300 mg/L research threshold)",
                "Secondary / Biological",
                elevated=True,
            )
        if ammonia > 20:
            add_step(
                "Ammonia Stripping / Nitrification",
                "Reduce elevated ammonia concentrations before reuse.",
                f"Ammonia = {ammonia:.1f} mg/L (> 20 mg/L research threshold)",
                "Nutrient Removal",
                elevated=True,
            )
        add_step(
            "Disinfection (Chlorination)",
            "Inactivate harmful microorganisms prior to storage.",
            "Baseline pathogen-control step.",
            "Disinfection",
        )
        add_step(
            "Storage",
            "Hold treated effluent safely before distribution or reuse.",
            "Final balancing and monitoring stage.",
            "Storage",
        )

        if bod <= 300 and ammonia <= 20:
            sector_title = "Potential High-Grade Non-Potable / Conditional Municipal Reuse"
            sector_summary = (
                "Notebook research rule flags low BOD/Ammonia relative to raw WTP thresholds. "
                "Further lab testing (pH, turbidity, pathogens, TDS, heavy metals) is strictly required "
                "before considering potable or direct-contact use."
            )
            reuse_options = [
                {"application": "Landscaping & Urban Irrigation", "suitability": "Potentially Suitable", "note": "Verify pathogen limits and residual disinfectant."},
                {"application": "Industrial Process Water", "suitability": "Potentially Suitable", "note": "Check hardness, TDS, and scaling potential."},
                {"application": "Toilet Flushing / Greywater Reuse", "suitability": "Potentially Suitable", "note": "Requires dual-reticulation compliance."},
                {"application": "Drinking / Potable Supply", "suitability": "Requires Extensive Verification", "note": "Not certified by this model; requires statutory water-safety testing."},
            ]
        else:
            sector_title = "Agriculture & Urban Non-Potable Reuse (Not for Drinking)"
            sector_summary = (
                "Elevated BOD or Ammonia detected despite Good WQI classification. "
                "Additional biological/nutrient polishing and laboratory verification are required."
            )
            reuse_options = [
                {"application": "Agricultural Irrigation (Non-food / Restricted)", "suitability": "Conditional", "note": "Subject to biological aeration and local effluent guidelines."},
                {"application": "Industrial Cooling Systems", "suitability": "Conditional", "note": "Manage ammonia/biofouling before closed-loop use."},
                {"application": "Toilet Flushing / Construction Dust Control", "suitability": "Conditional", "note": "Disinfection and turbidity checks required."},
                {"application": "Drinking / Food Processing", "suitability": "Not Recommended", "note": "BOD > 300 mg/L or Ammonia > 20 mg/L exceeds notebook threshold."},
            ]

    elif quality_category == "Moderate":
        add_step(
            "Screening",
            "Remove large solids and coarse debris.",
            "Baseline primary step for Moderate WQI class.",
            "Preliminary",
        )
        add_step(
            "Coagulation (Alum)",
            "Destabilize and bind fine colloidal particles.",
            "Baseline chemical-physical stage for Moderate class.",
            "Primary / Chemical",
        )
        add_step(
            "Flocculation",
            "Promote formation of larger settleable flocs.",
            "Follows coagulation to improve settling efficiency.",
            "Primary / Chemical",
        )
        add_step(
            "Sedimentation",
            "Settle flocs and heavy suspended solids.",
            "Follows flocculation to reduce downstream load.",
            "Primary / Physical",
        )
        if bod > 350:
            add_step(
                "Biological Treatment (Activated Sludge)",
                "Biologically degrade excess organic matter.",
                f"BOD = {bod:.1f} mg/L (> 350 mg/L threshold)",
                "Secondary / Biological",
                elevated=True,
            )
        if ammonia > 30:
            add_step(
                "Nitrification-Denitrification",
                "Convert ammonia biologically into harmless nitrogen gas.",
                f"Ammonia = {ammonia:.1f} mg/L (> 30 mg/L threshold)",
                "Nutrient Removal",
                elevated=True,
            )
        elif ammonia > 15:
            add_step(
                "Ammonia Stripping",
                "Reduce moderate ammonia levels via air stripping.",
                f"Ammonia = {ammonia:.1f} mg/L (> 15 mg/L threshold)",
                "Nutrient Removal",
                elevated=False,
            )
        if nitrate_tn > 65:
            add_step(
                "Ion Exchange",
                "Remove excess nitrate / total nitrogen.",
                f"Total Nitrogen = {nitrate_tn:.1f} mg/L (> 65 mg/L threshold)",
                "Nutrient Removal",
                elevated=True,
            )
        add_step(
            "Filtration",
            "Remove remaining suspended impurities.",
            "Polishing step prior to disinfection.",
            "Tertiary / Filtration",
        )
        add_step(
            "Disinfection (Chlorination)",
            "Reduce microbial and pathogen counts.",
            "Baseline disinfection step.",
            "Disinfection",
        )
        add_step(
            "Storage",
            "Safe holding before authorized non-potable distribution.",
            "Final balancing stage.",
            "Storage",
        )

        if ammonia > 30 or nitrate_tn > 65:
            sector_title = "Industrial Use & Restricted Agriculture"
            sector_summary = (
                "High nitrogen/ammonia loading restricts direct reuse. Apply nutrient removal "
                "and verify effluent compliance before application."
            )
            reuse_options = [
                {"application": "Industrial Cooling Towers", "suitability": "Conditional", "note": "Requires nutrient/biofouling control and corrosion testing."},
                {"application": "Non-Food Crop Irrigation", "suitability": "Conditional", "note": "Precaution required due to elevated nitrogen/ammonia."},
                {"application": "Construction / Compaction", "suitability": "Potentially Suitable", "note": "Post-filtration and disinfection required."},
                {"application": "Drinking / Potable Supply", "suitability": "Not Recommended", "note": "Moderate WQI with elevated nutrient load."},
            ]
        else:
            sector_title = "Agriculture, Industrial & Urban Non-Potable Reuse"
            sector_summary = (
                "Suitable candidate for non-potable reuse after completing the recommended "
                "coagulation, filtration, and disinfection stages and confirming lab compliance."
            )
            reuse_options = [
                {"application": "Agricultural Irrigation", "suitability": "Conditional", "note": "Verify pathogen and salinity limits per crop type."},
                {"application": "Industrial Processes (Textile/Paper/Cooling)", "suitability": "Potentially Suitable", "note": "Check colour, hardness, and dissolved solids."},
                {"application": "Toilet Flushing / Urban Greywater", "suitability": "Potentially Suitable", "note": "Requires residual disinfection monitoring."},
                {"application": "Drinking / Potable Supply", "suitability": "Not Recommended", "note": "Not suitable without advanced treatment and certification."},
            ]

    else:  # Poor
        add_step(
            "Screening",
            "Remove large debris and floating matter.",
            "Baseline preliminary step for Poor WQI class.",
            "Preliminary",
        )
        add_step(
            "Coagulation (Alum / FeCl3)",
            "Destabilize high concentrations of colloidal impurities.",
            "Heavy pollutant load baseline step.",
            "Primary / Chemical",
            elevated=True,
        )
        add_step(
            "Flocculation",
            "Aggregate destabilized particles into larger settleable flocs.",
            "Follows coagulation.",
            "Primary / Chemical",
        )
        add_step(
            "Sedimentation",
            "Settle dense flocs and suspended solids.",
            "Follows flocculation.",
            "Primary / Physical",
        )
        if bod > 500:
            add_step(
                "Extended Aeration / Activated Sludge",
                "Intensive aerobic digestion for heavy organic load.",
                f"BOD = {bod:.1f} mg/L (> 500 mg/L high-load threshold)",
                "Secondary / Biological",
                elevated=True,
            )
            add_step(
                "Secondary Clarifier",
                "Separate biological sludge after extended aeration.",
                "Paired with extended aeration for BOD > 500 mg/L.",
                "Secondary / Physical",
                elevated=True,
            )
        else:
            add_step(
                "Biological Treatment",
                "Aerobic digestion to reduce biodegradable organics.",
                f"BOD = {bod:.1f} mg/L (Poor quality baseline)",
                "Secondary / Biological",
            )
        if cod > 1000 and cod_bod_ratio > 2.5:
            add_step(
                "Chemical Oxidation (Ozone / H2O2)",
                "Break down recalcitrant non-biodegradable organic compounds.",
                f"COD = {cod:.1f} mg/L (> 1000) and COD/BOD = {cod_bod_ratio:.2f} (> 2.5)",
                "Advanced Treatment",
                elevated=True,
            )
        if ammonia > 40:
            add_step(
                "Nitrification-Denitrification",
                "Convert high ammonia loads into nitrogen gas.",
                f"Ammonia = {ammonia:.1f} mg/L (> 40 mg/L high-load threshold)",
                "Nutrient Removal",
                elevated=True,
            )
        elif ammonia > 25:
            add_step(
                "Ammonia Stripping",
                "Reduce elevated ammonia concentrations.",
                f"Ammonia = {ammonia:.1f} mg/L (> 25 mg/L threshold)",
                "Nutrient Removal",
            )
        if nitrate_tn > 70:
            add_step(
                "Denitrification + Ion Exchange",
                "Substantially reduce high nitrate / total nitrogen loads.",
                f"Total Nitrogen = {nitrate_tn:.1f} mg/L (> 70 mg/L threshold)",
                "Nutrient Removal",
                elevated=True,
            )
        if do_mg_l < 5:
            add_step(
                "Mechanical Aeration",
                "Increase dissolved oxygen to sustain aerobic treatment.",
                f"DO (est.) = {do_mg_l:.2f} mg/L (< 5.0 mg/L threshold)",
                "Aeration",
                elevated=True,
            )
        add_step(
            "Filtration",
            "Remove remaining fine suspended solids.",
            "Tertiary polishing step.",
            "Tertiary / Filtration",
        )
        add_step(
            "Activated Carbon Adsorption",
            "Remove dissolved organics, colour, and odour.",
            "Standard polishing step for Poor quality class.",
            "Advanced Treatment",
            elevated=True,
        )
        if bod > 500 or cod > 1000:
            add_step(
                "Reverse Osmosis (RO)",
                "Final membrane polishing for heavily polluted wastewater.",
                f"BOD = {bod:.1f} mg/L (> 500) or COD = {cod:.1f} mg/L (> 1000)",
                "Advanced Treatment",
                elevated=True,
            )
        add_step(
            "Disinfection (Chlorination / UV)",
            "Inactivate remaining pathogens before controlled discharge/reuse.",
            "Final safety barrier.",
            "Disinfection",
        )
        add_step(
            "Storage",
            "Controlled holding pending post-treatment laboratory verification.",
            "Final stage.",
            "Storage",
        )

        if bod > 500 or cod > 1000:
            sector_title = "Industrial Discharge / Advanced Treatment Required Before Reuse"
            sector_summary = (
                "Severely elevated organic load (BOD > 500 or COD > 1000 mg/L). Full advanced "
                "treatment (including Activated Carbon and RO) and lab clearance are required before any reuse."
            )
            reuse_options = [
                {"application": "Industrial Cooling (Post-Advanced Treatment)", "suitability": "Requires Advanced Treatment", "note": "Only after RO + Activated Carbon and lab verification."},
                {"application": "Agricultural / Food Crop Irrigation", "suitability": "Not Recommended", "note": "High organic load poses environmental and health risk."},
                {"application": "Landscaping / Urban Reuse", "suitability": "Not Recommended", "note": "Insufficient baseline quality without verified full treatment."},
                {"application": "Drinking / Recreational Use", "suitability": "Not Recommended", "note": "Unsafe without comprehensive multi-barrier treatment and certification."},
            ]
        else:
            sector_title = "Restricted — Non-Food Agriculture & Industrial Only"
            sector_summary = (
                "Suitable only for restricted non-food applications after completing biological, "
                "adsorption, and disinfection stages with confirmatory testing."
            )
            reuse_options = [
                {"application": "Afforestation / Non-Food Irrigation", "suitability": "Conditional", "note": "Only after biological treatment and disinfection."},
                {"application": "Industrial Non-Contact Cooling", "suitability": "Conditional", "note": "Requires monitoring of BOD, COD, and ammonia."},
                {"application": "Food Crop Irrigation", "suitability": "Not Recommended", "note": "Further testing and treatment required."},
                {"application": "Drinking / Recreational Use", "suitability": "Not Recommended", "note": "Not suitable for human contact or consumption."},
            ]

    return {
        "quality_category": quality_category,
        "sector_title": sector_title,
        "sector_summary": sector_summary,
        "steps": steps,
        "reuse_options": reuse_options,
        "limitations": [
            "Dataset lacks pH, TSS, TDS, turbidity, electrical conductivity, phosphorus, heavy metals, and microbial counts.",
            "Flow rates (Inflow/Outflow) have unlabelled units in the raw CSV and cannot size hydraulic units alone.",
            "Reuse suggestions assume treatment stages achieve target removals and pass local regulatory testing.",
        ],
        "disclaimer": SAFETY_DISCLAIMER,
    }
