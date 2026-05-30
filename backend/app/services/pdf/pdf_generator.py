from __future__ import annotations

import os
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.graphics.shapes import Drawing, String
from reportlab.graphics.charts.doughnut import Doughnut
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether,
)

from app.core.config import settings


def _fmt_percent(value: Any) -> str:
    try:
        return f"{float(value) * 100:.2f}%"
    except Exception:
        return "-"


def _fmt_float(value: Any, digits: int = 4) -> str:
    try:
        return f"{float(value):.{digits}f}"
    except Exception:
        return "-"


def _safe_text(value: Any) -> str:
    if value is None:
        return "-"
    return str(value)


def _risk_color(label: str):
    label = (label or "").strip().lower()
    if label == "high":
        return colors.HexColor("#a12c7b")
    if label == "medium":
        return colors.HexColor("#d19900")
    return colors.HexColor("#437a22")


# 0 -> green, 50 -> yellow, 100 -> red
def _probability_color(pct: float):
    pct = max(0, min(100, pct))

    if pct <= 50:
        ratio = pct / 50.0
        r = int(0 + (255 - 0) * ratio)
        g = 200
        b = 80
    else:
        ratio = (pct - 50) / 50.0
        r = 255
        g = int(200 - (200 - 60) * ratio)
        b = 60

    return colors.Color(r / 255, g / 255, b / 255)


def _build_styles():
    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#01696f"),
            alignment=TA_LEFT,
            spaceAfter=6,
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#666666"),
            spaceAfter=8,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SectionTitle",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#01696f"),
            spaceBefore=10,
            spaceAfter=6,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SubHeading",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#333333"),
            spaceBefore=6,
            spaceAfter=3,
        )
    )

    styles.add(
        ParagraphStyle(
            name="BodySmall",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=12.5,
            textColor=colors.HexColor("#222222"),
            spaceAfter=4,
        )
    )

    styles.add(
        ParagraphStyle(
            name="Muted",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#666666"),
            spaceAfter=4,
        )
    )

    styles.add(
        ParagraphStyle(
            name="BulletItem",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=12.5,
            leftIndent=12,
            bulletIndent=0,
            spaceAfter=4,
        )
    )

    styles.add(
        ParagraphStyle(
            name="TimelineHeading",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.5,
            leading=12,
            textColor=colors.HexColor("#01696f"),
            spaceAfter=2,
        )
    )

    styles.add(
        ParagraphStyle(
            name="TimelineBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#222222"),
            leftIndent=14,
            bulletIndent=0,
            spaceAfter=8,
        )
    )

    return styles


def _section_heading(text: str, styles):
    return Paragraph(text, styles["SectionTitle"])


def _paragraph(text: Any, styles, style_name: str = "BodySmall"):
    return Paragraph(_safe_text(text), styles[style_name])


def _bullet_list(items: List[str], styles):
    flow = []
    for item in items or []:
        flow.append(
            Paragraph(
                _safe_text(item),
                styles["BulletItem"],
                bulletText="•",
            )
        )
    return flow


def _meta_table(pdf_data: Dict[str, Any], styles):
    location = pdf_data.get("location", {}) or {}
    request = pdf_data.get("request", {}) or {}

    data = [
        [
            Paragraph(
                "<b>Location</b><br/>"
                + _safe_text(location.get("name")),
                styles["BodySmall"],
            ),
            Paragraph(
                "<b>Assessment Date</b><br/>"
                + _safe_text(request.get("resolved_date")),
                styles["BodySmall"],
            ),
            Paragraph(
                "<b>Generated At</b><br/>"
                + _safe_text(pdf_data.get("generated_at")),
                styles["BodySmall"],
            ),
        ]
    ]

    table = Table(data, colWidths=[60 * mm, 50 * mm, 60 * mm])

    table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#e3e3e3")),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#e3e3e3")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )

    return table


def _summary_card(
    summary: Dict[str, Any],
    scenario_results: List[Dict[str, Any]],
    styles,
):
    plain_english = _safe_text(summary.get("plain_english"))

    gauges = []

    for item in scenario_results or []:

        scenario = _safe_text(item.get("scenario")).upper()
        probability = float(item.get("probability") or 0)
        pct = max(0, min(probability * 100, 100))

        gauge_color = _probability_color(pct)

        gauge = Drawing(110, 115)

        donut = Doughnut()
        donut.x = 15
        donut.y = 22
        donut.width = 80
        donut.height = 80
        donut.data = [pct, 100 - pct]
        donut.slices.strokeWidth = 0
        donut.slices[0].fillColor = gauge_color
        donut.slices[1].fillColor = colors.HexColor("#ececec")
        donut.innerRadiusFraction = 0.75

        gauge.add(donut)

        gauge.add(
            String(
                55,
                105,
                "FLOOD RISK",
                textAnchor="middle",
                fontSize=7,
                fillColor=colors.HexColor("#777777"),
                fontName="Helvetica-Bold",
            )
        )

        gauge.add(
            String(
                55,
                60,
                f"{pct:.2f}%",
                textAnchor="middle",
                fontSize=11,
                fillColor=gauge_color,
                fontName="Helvetica-Bold",
            )
        )

        gauge.add(
            String(
                55,
                12,
                scenario,
                textAnchor="middle",
                fontSize=8,
                fillColor=colors.HexColor("#666666"),
                fontName="Helvetica-Bold",
            )
        )

        gauges.append(gauge)
            # Horizontal gauges row
    gauges_table = Table(
        [gauges],
        colWidths=[55 * mm] * max(1, len(gauges)),
    )

    gauges_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 2),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )

    box = Table(
        [
            [Paragraph("<b>Overview</b>", styles["BodySmall"])],
            [gauges_table],
            [Paragraph(plain_english, styles["BodySmall"])],
        ],
        colWidths=[170 * mm],
    )

    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f6fbfa")),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#d9ece8")),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )

    return box


def _simple_table(
    headers: List[str],
    rows: List[List[Any]],
    col_widths: List[float],
):
    data = [headers] + rows

    table = Table(
        data,
        colWidths=col_widths,
        repeatRows=1,
    )

    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f0ec")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#e1e1e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    return table


def _scenario_results_table(scenarios: List[Dict[str, Any]]):
    rows = []

    for row in scenarios or []:
        rows.append(
            [
                _safe_text(row.get("scenario")),
                _safe_text(row.get("label")),
                _fmt_percent(row.get("probability")),
            ]
        )

    return _simple_table(
        ["Scenario", "Risk Label", "Probability"],
        rows,
        [58 * mm, 50 * mm, 62 * mm],
    )


def _drivers_table(drivers: List[Dict[str, Any]]):
    rows = []

    for item in drivers or []:
        rows.append(
            [
                _safe_text(item.get("rank")),
                _safe_text(item.get("display_name")),
                _safe_text(item.get("value")),
                _fmt_float(item.get("importance"), 4),
            ]
        )

    return _simple_table(
        ["Rank", "Driver", "Value", "Importance"],
        rows,
        [12 * mm, 50 * mm, 60 * mm, 30 * mm],
    )


def _timeline_bullets(items: List[Dict[str, Any]], styles):
    flow = []

    for item in items or []:

        step = _safe_text(item.get("step"))
        phase = _safe_text(item.get("phase"))
        agent = _safe_text(item.get("agent"))
        description = _safe_text(item.get("description"))

        heading = f"{step}. {phase} — {agent}"

        flow.append(
            KeepTogether(
                [
                    Paragraph(
                        heading,
                        styles["TimelineHeading"],
                    ),
                    Paragraph(
                        description,
                        styles["TimelineBody"],
                        bulletText="•",
                    ),
                ]
            )
        )

    return flow
def _build_story(pdf_data: Dict[str, Any]):
    styles = _build_styles()
    story = []

    # Title
    story.append(
        Paragraph(
            _safe_text(pdf_data.get("report_title")),
            styles["ReportTitle"],
        )
    )

    story.append(
        Paragraph(
            " ",
            styles["ReportSubtitle"],
        )
    )

    story.append(Spacer(1, 4))

    # Metadata
    story.append(_meta_table(pdf_data, styles))
    story.append(Spacer(1, 10))

    # Summary with all gauges
    story.append(
        _summary_card(
            pdf_data.get("summary", {}),
            pdf_data.get("scenario_results", []),
            styles,
        )
    )

    story.append(Spacer(1, 12))

    # Scenario Results
    scenario_results = pdf_data.get("scenario_results") or []

    if scenario_results:
        story.append(
            _section_heading(
                "Scenario Results",
                styles,
            )
        )

        story.append(
            _paragraph(
                "Reported flood-risk results for each scenario evaluated in the current run.",
                styles,
                "Muted",
            )
        )

        story.append(
            _scenario_results_table(
                scenario_results
            )
        )

        story.append(Spacer(1, 10))

    # Scenario Interpretation
    scenario_analysis = pdf_data.get("scenario_analysis") or []

    if scenario_analysis:

        story.append(
            _section_heading(
                "Scenario Interpretation",
                styles,
            )
        )

        for item in scenario_analysis:

            story.append(
                Paragraph(
                    _safe_text(item.get("title")),
                    styles["SubHeading"],
                )
            )

            story.append(
                _paragraph(
                    item.get("body"),
                    styles,
                )
            )

        story.append(Spacer(1, 6))

    # Key Drivers
    top_drivers = pdf_data.get("top_drivers") or []

    if top_drivers:

        story.append(
            _section_heading(
                "Key Drivers",
                styles,
            )
        )

        story.append(
            _paragraph(
                "Top features with the strongest reported contribution to the modeled result.",
                styles,
                "Muted",
            )
        )

        story.append(
            _drivers_table(
                top_drivers
            )
        )

        story.append(Spacer(1, 10))

    # Interpretation
    interpretation = pdf_data.get("interpretation") or []

    if interpretation:

        story.append(
            _section_heading(
                "Interpretation",
                styles,
            )
        )

        story.extend(
            _bullet_list(
                interpretation,
                styles,
            )
        )

    # story.append(PageBreak())

    # Caveats
    caveats = pdf_data.get("caveats") or []

    if caveats:

        story.append(
            _section_heading(
                "Caveats",
                styles,
            )
        )

        story.extend(
            _bullet_list(
                caveats,
                styles,
            )
        )

        story.append(Spacer(1, 8))

    # Agent Timeline
    timeline = pdf_data.get("trace_timeline") or []

    if timeline:

        story.append(
            _section_heading(
                "Agent Timeline",
                styles,
            )
        )

        story.append(
            _paragraph(
                "Workflow steps executed to produce this assessment and report.",
                styles,
                "Muted",
            )
        )

        story.extend(
            _timeline_bullets(
                timeline,
                styles,
            )
        )

        story.append(Spacer(1, 10))

    # Footer
    story.append(Spacer(1, 16))

    story.append(
        Paragraph(
            "<para align='center'>Generated by Flood Risk Agent</para>",
            styles["Muted"],
        )
    )

    return story


def generate_pdf_report(
    pdf_data: dict,
    thread_id: str,
) -> str:
    """
    Build the flood-risk PDF report with ReportLab
    and save it to REPORTS_DIR.
    """

    os.makedirs(
        settings.REPORTS_DIR,
        exist_ok=True,
    )

    output_path = os.path.join(
        settings.REPORTS_DIR,
        f"{thread_id}.pdf",
    )

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=18 * mm,
        bottomMargin=16 * mm,
        title=pdf_data.get(
            "report_title",
            "Flood Risk Assessment Report",
        ),
        author="Flood Risk Agent Demo",
    )

    story = _build_story(pdf_data)

    doc.build(story)

    return output_path