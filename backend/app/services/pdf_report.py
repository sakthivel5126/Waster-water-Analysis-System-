"""PDF analysis report generator built with ReportLab."""

from __future__ import annotations

import io
from typing import Any

from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

PRIMARY_BLUE = colors.HexColor("#1d4ed8")
LIGHT_BLUE = colors.HexColor("#eff6ff")
DARK_SLATE = colors.HexColor("#0f172a")
MUTED_SLATE = colors.HexColor("#475569")
BORDER_GRAY = colors.HexColor("#cbd5e1")


def _category_color(category: str) -> colors.Color:
    if category == "Good":
        return colors.HexColor("#16a34a")
    if category == "Moderate":
        return colors.HexColor("#d97706")
    return colors.HexColor("#dc2626")


def _build_wqi_bar(wqi: float, category: str) -> Drawing:
    """Create a vector WQI horizontal gauge bar (0–100) with scale bands."""
    width = 460
    height = 46
    d = Drawing(width, height)

    # Background bands
    d.add(Rect(0, 18, width * 0.55, 16, fillColor=colors.HexColor("#fecaca"), strokeColor=None))
    d.add(Rect(width * 0.55, 18, width * 0.20, 16, fillColor=colors.HexColor("#fde68a"), strokeColor=None))
    d.add(Rect(width * 0.75, 18, width * 0.25, 16, fillColor=colors.HexColor("#bbf7d0"), strokeColor=None))

    # Marker for calculated WQI
    pos_x = max(0, min(100, wqi)) / 100.0 * width
    marker_col = _category_color(category)
    d.add(Rect(pos_x - 3, 14, 6, 24, fillColor=marker_col, strokeColor=colors.white, strokeWidth=1))

    # Labels
    d.add(String(0, 4, "0  Poor (0–54.9)", fontSize=7, fillColor=MUTED_SLATE))
    d.add(String(width * 0.55 - 8, 4, "55  Moderate", fontSize=7, fillColor=MUTED_SLATE))
    d.add(String(width * 0.75 - 6, 4, "75  Good", fontSize=7, fillColor=MUTED_SLATE))
    d.add(String(width - 18, 4, "100", fontSize=7, fillColor=MUTED_SLATE))
    d.add(String(max(0, min(width - 70, pos_x - 24)), 39, f"WQI: {wqi:.2f}", fontSize=8, fontName="Helvetica-Bold", fillColor=DARK_SLATE))
    return d


def generate_pdf_report(record: dict[str, Any]) -> bytes:
    """Render an analysis record dictionary into PDF bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title=f"Wastewater Analysis Report {record.get('id', '')}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.white,
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#dbeafe"),
    )
    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=PRIMARY_BLUE,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=DARK_SLATE,
        leading=12,
    )
    disclaimer_style = ParagraphStyle(
        "DisclaimerStyle",
        parent=styles["Normal"],
        fontSize=7.5,
        textColor=MUTED_SLATE,
        leading=10,
    )

    elements: list[Any] = []

    # Banner Header
    header_data = [
        [
            Paragraph("Wastewater Quality Analysis Report", title_style),
        ],
        [
            Paragraph(
                f"Analysis ID: {record.get('id', 'N/A')}  |  Date: {record.get('created_at', 'N/A')}  |  Model: {record.get('model_name', 'Random Forest')} (v{record.get('model_version', '1.0.0')})",
                subtitle_style,
            )
        ],
    ]
    header_table = Table(header_data, colWidths=[17.4 * cm])
    header_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PRIMARY_BLUE),
                ("TOPPADDING", (0, 0), (-1, 0), 12),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    elements.append(header_table)
    elements.append(Spacer(1, 10))

    # Summary KPI row
    pred_cat = record.get("predicted_category", "Unknown")
    wqi_val = float(record.get("wqi", 0.0))
    wqi_cat = record.get("wqi_category", "Unknown")
    kpi_data = [
        ["Predicted Quality (ML)", "Calculated WQI", "WQI Category", "Analysis Type"],
        [pred_cat, f"{wqi_val:.2f} / 100", wqi_cat, str(record.get("analysis_type", "single")).title()],
    ]
    kpi_table = Table(kpi_data, colWidths=[4.35 * cm] * 4)
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), MUTED_SLATE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 11),
                ("TEXTCOLOR", (0, 1), (0, 1), _category_color(pred_cat)),
                ("TEXTCOLOR", (2, 1), (2, 1), _category_color(wqi_cat)),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 8))
    elements.append(_build_wqi_bar(wqi_val, wqi_cat))

    if record.get("disagreement_note"):
        elements.append(Spacer(1, 6))
        elements.append(Paragraph(f"<b>ML vs WQI Notice:</b> {record['disagreement_note']}", body_style))

    # Input & Derived Parameters
    elements.append(Paragraph("Input & Derived Wastewater Parameters", section_style))
    inputs = record.get("input_parameters", {})
    derived = record.get("engineered_features", {})
    units = {
        "Temperature": "°C",
        "BOD": "mg/L",
        "COD": "mg/L",
        "Nitrate_TN": "mg/L",
        "Ammonia": "mg/L",
        "Inflow": "ML/day (dataset scale)",
        "Outflow": "ML/day (dataset scale)",
        "DO_mg_L": "mg/L (est.)",
        "COD_BOD_ratio": "ratio",
        "BOD_removal_pct": "% (flow proxy)",
        "Organic_Load": "BOD × flow",
    }
    param_rows = [["Parameter", "Value", "Unit", "Type"]]
    for k, v in inputs.items():
        param_rows.append([k, f"{v}", units.get(k, "-"), "Input"])
    for k, v in derived.items():
        param_rows.append([k, f"{v}", units.get(k, "-"), "Derived"])

    param_table = Table(param_rows, colWidths=[5.2 * cm, 3.6 * cm, 5.4 * cm, 3.2 * cm])
    param_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BLUE]),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(param_table)

    # Model-Estimated Class Probabilities
    elements.append(Paragraph("Model-Estimated Class Probabilities", section_style))
    probs = record.get("class_probabilities", {})
    prob_rows = [["Quality Category", "Estimated Probability"]]
    for cls in ("Good", "Moderate", "Poor"):
        p_val = float(probs.get(cls, 0.0))
        prob_rows.append([cls, f"{p_val * 100:.2f}%"])
    prob_table = Table(prob_rows, colWidths=[8.7 * cm, 8.7 * cm])
    prob_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BLUE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(prob_table)
    elements.append(Spacer(1, 3))
    elements.append(
        Paragraph(
            "Probabilities represent Random Forest class vote estimates — not guaranteed confidence or water safety certification.",
            disclaimer_style,
        )
    )

    # Treatment Recommendations
    treatment = record.get("treatment", {})
    elements.append(Paragraph("Recommended Treatment Process", section_style))
    elements.append(Paragraph(f"<b>{treatment.get('sector_title', '')}</b>: {treatment.get('sector_summary', '')}", body_style))
    elements.append(Spacer(1, 4))

    step_rows = [["#", "Stage", "Purpose", "Trigger / Condition"]]
    for st in treatment.get("steps", []):
        step_rows.append(
            [
                str(st.get("step_number", "")),
                Paragraph(str(st.get("name", "")), body_style),
                Paragraph(str(st.get("purpose", "")), body_style),
                Paragraph(str(st.get("trigger_condition", "")), body_style),
            ]
        )
    step_table = Table(step_rows, colWidths=[0.8 * cm, 4.4 * cm, 6.2 * cm, 6.0 * cm])
    step_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BLUE]),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(step_table)

    # Reuse Options
    reuse_opts = treatment.get("reuse_options", [])
    if reuse_opts:
        elements.append(Paragraph("Potential Water Reuse Applications", section_style))
        reuse_rows = [["Application", "Suitability", "Notes"]]
        for opt in reuse_opts:
            reuse_rows.append(
                [
                    Paragraph(str(opt.get("application", "")), body_style),
                    str(opt.get("suitability", "")),
                    Paragraph(str(opt.get("note", "")), body_style),
                ]
            )
        reuse_table = Table(reuse_rows, colWidths=[5.4 * cm, 4.0 * cm, 8.0 * cm])
        reuse_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BLUE),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(reuse_table)

    # Warnings & Disclaimers
    warnings = record.get("validation_warnings", [])
    if warnings:
        elements.append(Paragraph("Validation & Distribution Warnings", section_style))
        for w in warnings:
            elements.append(Paragraph(f"• {w}", disclaimer_style))

    elements.append(Spacer(1, 10))
    elements.append(Paragraph("<b>Limitations & Safety Disclaimer</b>", body_style))
    elements.append(Paragraph(str(treatment.get("disclaimer", "")).replace("Melbourne wastewater dataset", "reference wastewater dataset"), disclaimer_style))

    doc.build(elements)
    return buffer.getvalue()
