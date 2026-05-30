import os
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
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
            name="Badge",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=colors.white,
            alignment=TA_LEFT,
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
        flow.append(Paragraph(item, styles["BulletItem"], bulletText="•"))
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
        ],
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

# def _meta_table(pdf_data: Dict[str, Any], styles):
#     location = pdf_data.get("location", {}) or {}
#     request = pdf_data.get("request", {}) or {}

#     data = [
#         [
#             Paragraph("<b>Generated At</b><br/>" + _safe_text(pdf_data.get("generated_at")), styles["BodySmall"]),
#             Paragraph("<b>Thread ID</b><br/>" + _safe_text(pdf_data.get("thread_id")), styles["BodySmall"]),
#             Paragraph("<b>Run ID</b><br/>" + _safe_text(pdf_data.get("run_id")), styles["BodySmall"]),
#         ],
#         [
#             # Paragraph(
#             #     "<b>Location</b><br/>"
#             #     + _safe_text(location.get("name"))
#             #     + "<br/><font color='#666666'>Latitude: "
#             #     + _safe_text(location.get("lat"))
#             #     + " | Longitude: "
#             #     + _safe_text(location.get("lon"))
#             #     + "</font>",
#             #     styles["BodySmall"],
#             # ),
#             # "",
#             # Paragraph(
#             #     "<b>Assessment Date</b><br/>"
#             #     + _safe_text(request.get("resolved_date"))
#             #     + "<br/><font color='#666666'>"
#             #     + _safe_text(request.get("date_note"))
#             #     + "</font>",
#             #     styles["BodySmall"],
#             # ),
#             Paragraph(
#                 "<b>Location</b><br/>"
#                 + _safe_text(location.get("name")),
#                 styles["BodySmall"],
#             ),
#             "",
#             Paragraph(
#                 "<b>Assessment Date</b><br/>"
#                 + _safe_text(request.get("resolved_date")),
#                 styles["BodySmall"],
#             ),
#         ],
#     ]

#     table = Table(data, colWidths=[60 * mm, 50 * mm, 60 * mm])
#     table.setStyle(
#         TableStyle(
#             [
#                 ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#e3e3e3")),
#                 ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#e3e3e3")),
#                 ("BACKGROUND", (0, 0), (-1, -1), colors.white),
#                 ("VALIGN", (0, 0), (-1, -1), "TOP"),
#                 ("LEFTPADDING", (0, 0), (-1, -1), 8),
#                 ("RIGHTPADDING", (0, 0), (-1, -1), 8),
#                 ("TOPPADDING", (0, 0), (-1, -1), 8),
#                 ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
#                 ("SPAN", (0, 1), (1, 1)),
#             ]
#         )
#     )
#     return table


def _summary_card(summary: Dict[str, Any], styles):
    label = _safe_text(summary.get("headline_label"))
    probability = _fmt_percent(summary.get("headline_probability"))
    plain_english = _safe_text(summary.get("plain_english"))
    badge_color = _risk_color(label)

    badge = Table(
        [[Paragraph(f"{label} — {probability}", styles["Badge"])]],
        colWidths=[70 * mm],
    )
    badge.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), badge_color),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
                ("ROUNDEDCORNERS", [10, 10, 10, 10]),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )

    box = Table(
        [
            [Paragraph("<b>Executive Summary</b>", styles["BodySmall"])],
            [badge],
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
            ]
        )
    )
    return box


def _simple_table(headers: List[str], rows: List[List[Any]], col_widths: List[float]):
    data = [headers] + rows
    table = Table(data, colWidths=col_widths, repeatRows=1)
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
        [18 * mm, 78 * mm, 32 * mm, 42 * mm],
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
                    Paragraph(heading, styles["TimelineHeading"]),
                    Paragraph(description, styles["TimelineBody"], bulletText="•"),
                ]
            )
        )

    return flow


def _build_story(pdf_data: Dict[str, Any]):
    styles = _build_styles()
    story = []

    story.append(Paragraph(_safe_text(pdf_data.get("report_title")), styles["ReportTitle"]))
    story.append(Paragraph("Model-based, point-specific flood risk assessment report.", styles["ReportSubtitle"]))
    story.append(Spacer(1, 4))

    story.append(_meta_table(pdf_data, styles))
    story.append(Spacer(1, 10))

    story.append(_summary_card(pdf_data.get("summary", {}), styles))
    story.append(Spacer(1, 12))

    scenario_results = pdf_data.get("scenario_results") or []
    if scenario_results:
        story.append(_section_heading("Scenario Results", styles))
        story.append(_paragraph("Reported flood-risk results for each scenario evaluated in the current run.", styles, "Muted"))
        story.append(_scenario_results_table(scenario_results))
        story.append(Spacer(1, 10))

    scenario_analysis = pdf_data.get("scenario_analysis") or []
    if scenario_analysis:
        story.append(_section_heading("Scenario Interpretation", styles))
        for item in scenario_analysis:
            story.append(Paragraph(_safe_text(item.get("title")), styles["SubHeading"]))
            story.append(_paragraph(item.get("body"), styles))
        story.append(Spacer(1, 6))

    top_drivers = pdf_data.get("top_drivers") or []
    if top_drivers:
        story.append(_section_heading("Key Drivers", styles))
        story.append(_paragraph("Top features with the strongest reported contribution to the modeled result.", styles, "Muted"))
        story.append(_drivers_table(top_drivers))
        story.append(Spacer(1, 10))

    interpretation = pdf_data.get("interpretation") or []
    if interpretation:
        story.append(_section_heading("Interpretation", styles))
        story.extend(_bullet_list(interpretation, styles))

    story.append(PageBreak())

    caveats = pdf_data.get("caveats") or []
    if caveats:
        story.append(_section_heading("Caveats", styles))
        story.extend(_bullet_list(caveats, styles))
        story.append(Spacer(1, 8))

    timeline = pdf_data.get("trace_timeline") or []
    if timeline:
        story.append(_section_heading("Agent Timeline", styles))
        story.append(_paragraph("Workflow steps executed to produce this assessment and report.", styles, "Muted"))
        story.extend(_timeline_bullets(timeline, styles))
        story.append(Spacer(1, 10))

    story.append(Spacer(1, 16))
    story.append(Paragraph("Generated by Flood Risk Agent Demo", styles["Muted"]))

    return story


def generate_pdf_report(pdf_data: dict, thread_id: str) -> str:
    """
    Build the flood-risk PDF report with ReportLab and save it to REPORTS_DIR.
    """
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)
    output_path = os.path.join(settings.REPORTS_DIR, f"{thread_id}.pdf")

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=18 * mm,
        bottomMargin=16 * mm,
        title=pdf_data.get("report_title", "Flood Risk Assessment Report"),
        author="Flood Risk Agent Demo",
    )

    story = _build_story(pdf_data)
    doc.build(story)

    return output_path



# import os
# from typing import Any, Dict, List

# from reportlab.lib import colors
# from reportlab.lib.enums import TA_LEFT
# from reportlab.lib.pagesizes import A4
# from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
# from reportlab.lib.units import mm
# from reportlab.platypus import (
#     SimpleDocTemplate,
#     Paragraph,
#     Spacer,
#     Table,
#     TableStyle,
#     PageBreak,
#     KeepTogether,
# )

# from app.core.config import settings


# def _fmt_percent(value: Any) -> str:
#     try:
#         return f"{float(value) * 100:.2f}%"
#     except Exception:
#         return "-"


# def _fmt_float(value: Any, digits: int = 4) -> str:
#     try:
#         return f"{float(value):.{digits}f}"
#     except Exception:
#         return "-"


# def _safe_text(value: Any) -> str:
#     if value is None:
#         return "-"
#     return str(value)


# def _risk_color(label: str):
#     label = (label or "").strip().lower()
#     if label == "high":
#         return colors.HexColor("#a12c7b")
#     if label == "medium":
#         return colors.HexColor("#d19900")
#     return colors.HexColor("#437a22")


# def _build_styles():
#     styles = getSampleStyleSheet()

#     styles.add(
#         ParagraphStyle(
#             name="ReportTitle",
#             parent=styles["Title"],
#             fontName="Helvetica-Bold",
#             fontSize=22,
#             leading=26,
#             textColor=colors.HexColor("#01696f"),
#             alignment=TA_LEFT,
#             spaceAfter=6,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="ReportSubtitle",
#             parent=styles["Normal"],
#             fontName="Helvetica",
#             fontSize=10,
#             leading=13,
#             textColor=colors.HexColor("#666666"),
#             spaceAfter=8,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="SectionTitle",
#             parent=styles["Heading2"],
#             fontName="Helvetica-Bold",
#             fontSize=14,
#             leading=18,
#             textColor=colors.HexColor("#01696f"),
#             spaceBefore=10,
#             spaceAfter=6,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="SubHeading",
#             parent=styles["Heading3"],
#             fontName="Helvetica-Bold",
#             fontSize=11,
#             leading=14,
#             textColor=colors.HexColor("#333333"),
#             spaceBefore=6,
#             spaceAfter=3,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="BodySmall",
#             parent=styles["Normal"],
#             fontName="Helvetica",
#             fontSize=9.5,
#             leading=12.5,
#             textColor=colors.HexColor("#222222"),
#             spaceAfter=4,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="Muted",
#             parent=styles["Normal"],
#             fontName="Helvetica",
#             fontSize=9,
#             leading=12,
#             textColor=colors.HexColor("#666666"),
#             spaceAfter=4,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="BulletItem",
#             parent=styles["Normal"],
#             fontName="Helvetica",
#             fontSize=9.5,
#             leading=12.5,
#             leftIndent=12,
#             bulletIndent=0,
#             spaceAfter=4,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="Badge",
#             parent=styles["Normal"],
#             fontName="Helvetica-Bold",
#             fontSize=14,
#             leading=18,
#             textColor=colors.white,
#             alignment=TA_LEFT,
#         )
#     )

#     return styles


# def _section_heading(text: str, styles):
#     return Paragraph(text, styles["SectionTitle"])


# def _paragraph(text: Any, styles, style_name: str = "BodySmall"):
#     return Paragraph(_safe_text(text), styles[style_name])


# def _bullet_list(items: List[str], styles):
#     flow = []
#     for item in items or []:
#         flow.append(Paragraph(item, styles["BulletItem"], bulletText="•"))
#     return flow


# def _meta_table(pdf_data: Dict[str, Any]):
#     location = pdf_data.get("location", {}) or {}
#     request = pdf_data.get("request", {}) or {}

#     data = [
#         [
#             Paragraph("<b>Generated At</b><br/>" + _safe_text(pdf_data.get("generated_at")), _build_styles()["BodySmall"]),
#             Paragraph("<b>Thread ID</b><br/>" + _safe_text(pdf_data.get("thread_id")), _build_styles()["BodySmall"]),
#             Paragraph("<b>Run ID</b><br/>" + _safe_text(pdf_data.get("run_id")), _build_styles()["BodySmall"]),
#         ],
#         [
#             Paragraph(
#                 "<b>Location</b><br/>"
#                 + _safe_text(location.get("name"))
#                 + "<br/><font color='#666666'>Latitude: "
#                 + _safe_text(location.get("lat"))
#                 + " | Longitude: "
#                 + _safe_text(location.get("lon"))
#                 + "</font>",
#                 _build_styles()["BodySmall"],
#             ),
#             "",
#             Paragraph(
#                 "<b>Assessment Date</b><br/>"
#                 + _safe_text(request.get("resolved_date"))
#                 + "<br/><font color='#666666'>"
#                 + _safe_text(request.get("date_note"))
#                 + "</font>",
#                 _build_styles()["BodySmall"],
#             ),
#         ],
#     ]

#     table = Table(data, colWidths=[60 * mm, 50 * mm, 60 * mm])
#     table.setStyle(
#         TableStyle(
#             [
#                 ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#e3e3e3")),
#                 ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#e3e3e3")),
#                 ("BACKGROUND", (0, 0), (-1, -1), colors.white),
#                 ("VALIGN", (0, 0), (-1, -1), "TOP"),
#                 ("LEFTPADDING", (0, 0), (-1, -1), 8),
#                 ("RIGHTPADDING", (0, 0), (-1, -1), 8),
#                 ("TOPPADDING", (0, 0), (-1, -1), 8),
#                 ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
#                 ("SPAN", (0, 1), (1, 1)),
#             ]
#         )
#     )
#     return table


# def _summary_card(summary: Dict[str, Any], styles):
#     label = _safe_text(summary.get("headline_label"))
#     probability = _fmt_percent(summary.get("headline_probability"))
#     plain_english = _safe_text(summary.get("plain_english"))
#     badge_color = _risk_color(label)

#     badge = Table(
#         [[Paragraph(f"{label} — {probability}", styles["Badge"])]],
#         colWidths=[70 * mm],
#     )
#     badge.setStyle(
#         TableStyle(
#             [
#                 ("BACKGROUND", (0, 0), (-1, -1), badge_color),
#                 ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
#                 ("ROUNDEDCORNERS", [10, 10, 10, 10]),
#                 ("LEFTPADDING", (0, 0), (-1, -1), 10),
#                 ("RIGHTPADDING", (0, 0), (-1, -1), 10),
#                 ("TOPPADDING", (0, 0), (-1, -1), 7),
#                 ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
#             ]
#         )
#     )

#     box = Table(
#         [[
#             Paragraph("<b>Executive Summary</b>", styles["BodySmall"]),
#         ], [
#             badge,
#         ], [
#             Paragraph(plain_english, styles["BodySmall"]),
#         ]],
#         colWidths=[170 * mm],
#     )
#     box.setStyle(
#         TableStyle(
#             [
#                 ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f6fbfa")),
#                 ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#d9ece8")),
#                 ("LEFTPADDING", (0, 0), (-1, -1), 12),
#                 ("RIGHTPADDING", (0, 0), (-1, -1), 12),
#                 ("TOPPADDING", (0, 0), (-1, -1), 10),
#                 ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
#             ]
#         )
#     )
#     return box


# def _simple_table(headers: List[str], rows: List[List[Any]], col_widths: List[float]):
#     data = [headers] + rows
#     table = Table(data, colWidths=col_widths, repeatRows=1)
#     table.setStyle(
#         TableStyle(
#             [
#                 ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f0ec")),
#                 ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
#                 ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
#                 ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
#                 ("FONTSIZE", (0, 0), (-1, -1), 9),
#                 ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#e1e1e1")),
#                 ("VALIGN", (0, 0), (-1, -1), "TOP"),
#                 ("LEFTPADDING", (0, 0), (-1, -1), 6),
#                 ("RIGHTPADDING", (0, 0), (-1, -1), 6),
#                 ("TOPPADDING", (0, 0), (-1, -1), 6),
#                 ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
#             ]
#         )
#     )
#     return table


# def _scenario_results_table(scenarios: List[Dict[str, Any]]):
#     rows = []
#     for row in scenarios or []:
#         rows.append(
#             [
#                 _safe_text(row.get("scenario")),
#                 _safe_text(row.get("label")),
#                 _fmt_percent(row.get("probability")),
#             ]
#         )
#     return _simple_table(
#         ["Scenario", "Risk Label", "Probability"],
#         rows,
#         [58 * mm, 50 * mm, 62 * mm],
#     )


# def _drivers_table(drivers: List[Dict[str, Any]]):
#     rows = []
#     for item in drivers or []:
#         rows.append(
#             [
#                 _safe_text(item.get("rank")),
#                 _safe_text(item.get("display_name")),
#                 _safe_text(item.get("value")),
#                 _fmt_float(item.get("importance"), 4),
#             ]
#         )
#     return _simple_table(
#         ["Rank", "Driver", "Value", "Importance"],
#         rows,
#         [18 * mm, 78 * mm, 32 * mm, 42 * mm],
#     )


# def _timeline_table(items: List[Dict[str, Any]]):
#     rows = []
#     for item in items or []:
#         rows.append(
#             [
#                 _safe_text(item.get("step")),
#                 _safe_text(item.get("stage")),
#                 _safe_text(item.get("node")),
#                 _safe_text(item.get("action")),
#                 _safe_text(item.get("result")),
#             ]
#         )
#     return _simple_table(
#         ["Step", "Stage", "Agent", "Action", "Result"],
#         rows,
#         [12 * mm, 26 * mm, 32 * mm, 58 * mm, 52 * mm],
#     )


# def _build_story(pdf_data: Dict[str, Any]):
#     styles = _build_styles()
#     story = []

#     story.append(Paragraph(_safe_text(pdf_data.get("report_title")), styles["ReportTitle"]))
#     story.append(Paragraph("Model-based, point-specific flood risk assessment report.", styles["ReportSubtitle"]))
#     story.append(Spacer(1, 4))

#     story.append(_meta_table(pdf_data))
#     story.append(Spacer(1, 10))

#     story.append(_summary_card(pdf_data.get("summary", {}), styles))
#     story.append(Spacer(1, 12))

#     scenario_results = pdf_data.get("scenario_results") or []
#     if scenario_results:
#         story.append(_section_heading("Scenario Results", styles))
#         story.append(_paragraph("Reported flood-risk results for each scenario evaluated in the current run.", styles, "Muted"))
#         story.append(_scenario_results_table(scenario_results))
#         story.append(Spacer(1, 10))

#     scenario_analysis = pdf_data.get("scenario_analysis") or []
#     if scenario_analysis:
#         story.append(_section_heading("Scenario Interpretation", styles))
#         for item in scenario_analysis:
#             story.append(Paragraph(_safe_text(item.get("title")), styles["SubHeading"]))
#             story.append(_paragraph(item.get("body"), styles))
#         story.append(Spacer(1, 6))

#     top_drivers = pdf_data.get("top_drivers") or []
#     if top_drivers:
#         story.append(_section_heading("Key Drivers", styles))
#         story.append(_paragraph("Top features with the strongest reported contribution to the modeled result.", styles, "Muted"))
#         story.append(_drivers_table(top_drivers))
#         story.append(Spacer(1, 10))

#     interpretation = pdf_data.get("interpretation") or []
#     if interpretation:
#         story.append(_section_heading("Interpretation", styles))
#         story.extend(_bullet_list(interpretation, styles))

#     story.append(PageBreak())

#     caveats = pdf_data.get("caveats") or []
#     if caveats:
#         story.append(_section_heading("Caveats", styles))
#         story.extend(_bullet_list(caveats, styles))
#         story.append(Spacer(1, 8))

#     timeline = pdf_data.get("trace_timeline") or []
#     if timeline:
#         story.append(_section_heading("Agent Timeline", styles))
#         story.append(_paragraph("Workflow steps executed to produce this assessment and report.", styles, "Muted"))
#         story.append(_timeline_table(timeline))
#         story.append(Spacer(1, 10))

#     story.append(Spacer(1, 16))
#     story.append(Paragraph("Generated by Flood Risk Agent Demo", styles["Muted"]))

#     return story


# def generate_pdf_report(pdf_data: dict, thread_id: str) -> str:
#     """
#     Build the flood-risk PDF report with ReportLab and save it to REPORTS_DIR.
#     """
#     os.makedirs(settings.REPORTS_DIR, exist_ok=True)
#     output_path = os.path.join(settings.REPORTS_DIR, f"{thread_id}.pdf")

#     doc = SimpleDocTemplate(
#         output_path,
#         pagesize=A4,
#         leftMargin=16 * mm,
#         rightMargin=16 * mm,
#         topMargin=18 * mm,
#         bottomMargin=16 * mm,
#         title=pdf_data.get("report_title", "Flood Risk Assessment Report"),
#         author="Flood Risk Agent Demo",
#     )

#     story = _build_story(pdf_data)
#     doc.build(story)

#     return output_path









# from __future__ import annotations

# import os
# from typing import Any, Dict, List

# from reportlab.lib import colors
# from reportlab.lib.enums import TA_LEFT
# from reportlab.lib.pagesizes import A4
# from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
# from reportlab.lib.units import mm
# from reportlab.platypus import (
#     SimpleDocTemplate,
#     Paragraph,
#     Spacer,
#     Table,
#     TableStyle,
#     ListFlowable,
#     ListItem,
#     PageBreak,
# )


# PRIMARY = colors.HexColor("#01696f")
# BG_SOFT = colors.HexColor("#f4f8f8")
# GRID = colors.HexColor("#d9d9d9")
# TEXT = colors.HexColor("#222222")
# MUTED = colors.HexColor("#666666")
# HIGH = colors.HexColor("#a12c7b")
# MEDIUM = colors.HexColor("#d19900")
# LOW = colors.HexColor("#437a22")


# def _risk_color(label: str):
#     normalized = str(label or "").strip().lower()
#     if normalized == "high":
#         return HIGH
#     if normalized == "medium":
#         return MEDIUM
#     return LOW


# def _safe_str(value: Any, fallback: str = "-") -> str:
#     if value is None or value == "":
#         return fallback
#     return str(value)


# def _pct(value: Any) -> str:
#     try:
#         return f"{float(value) * 100:.2f}%"
#     except Exception:
#         return "-"


# def _num(value: Any) -> str:
#     try:
#         v = float(value)
#         if abs(v) >= 100:
#             return f"{v:.2f}"
#         if abs(v) >= 1:
#             return f"{v:.3f}"
#         return f"{v:.4f}"
#     except Exception:
#         return _safe_str(value)


# def _build_styles():
#     styles = getSampleStyleSheet()

#     styles.add(
#         ParagraphStyle(
#             name="ReportTitle",
#             parent=styles["Heading1"],
#             fontName="Helvetica-Bold",
#             fontSize=20,
#             leading=24,
#             textColor=PRIMARY,
#             spaceAfter=8,
#             alignment=TA_LEFT,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="SectionHeading",
#             parent=styles["Heading2"],
#             fontName="Helvetica-Bold",
#             fontSize=13,
#             leading=16,
#             textColor=PRIMARY,
#             spaceBefore=12,
#             spaceAfter=6,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="Body",
#             parent=styles["BodyText"],
#             fontName="Helvetica",
#             fontSize=9.5,
#             leading=13,
#             textColor=TEXT,
#             spaceAfter=4,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="Muted",
#             parent=styles["BodyText"],
#             fontName="Helvetica",
#             fontSize=8.5,
#             leading=11,
#             textColor=MUTED,
#             spaceAfter=4,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="Small",
#             parent=styles["BodyText"],
#             fontName="Helvetica",
#             fontSize=8,
#             leading=10,
#             textColor=TEXT,
#             spaceAfter=2,
#         )
#     )

#     styles.add(
#         ParagraphStyle(
#             name="SummaryBadge",
#             parent=styles["BodyText"],
#             fontName="Helvetica-Bold",
#             fontSize=12,
#             leading=14,
#             textColor=colors.white,
#             alignment=TA_LEFT,
#         )
#     )

#     return styles


# def _styled_table(data: List[List[Any]], col_widths=None, header_bg=BG_SOFT) -> Table:
#     table = Table(data, colWidths=col_widths, repeatRows=1)
#     table.setStyle(
#         TableStyle(
#             [
#                 ("BACKGROUND", (0, 0), (-1, 0), header_bg),
#                 ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#183233")),
#                 ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
#                 ("FONTSIZE", (0, 0), (-1, -1), 8.5),
#                 ("LEADING", (0, 0), (-1, -1), 10.5),
#                 ("GRID", (0, 0), (-1, -1), 0.5, GRID),
#                 ("VALIGN", (0, 0), (-1, -1), "TOP"),
#                 ("LEFTPADDING", (0, 0), (-1, -1), 6),
#                 ("RIGHTPADDING", (0, 0), (-1, -1), 6),
#                 ("TOPPADDING", (0, 0), (-1, -1), 5),
#                 ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
#             ]
#         )
#     )
#     return table


# def generate_pdf_report(pdf_data: Dict[str, Any], thread_id: str, reports_dir: str = "./reports") -> str:
#     os.makedirs(reports_dir, exist_ok=True)
#     output_path = os.path.join(reports_dir, f"{thread_id}.pdf")

#     styles = _build_styles()
#     doc = SimpleDocTemplate(
#         output_path,
#         pagesize=A4,
#         leftMargin=16 * mm,
#         rightMargin=16 * mm,
#         topMargin=18 * mm,
#         bottomMargin=16 * mm,
#         title=pdf_data.get("report_title", "Flood Risk Assessment Report"),
#         author="Flood Risk Agent",
#     )

#     story = []

#     story.append(Paragraph(_safe_str(pdf_data.get("report_title")), styles["ReportTitle"]))
#     story.append(Spacer(1, 4))

#     meta_data = [
#         ["Generated At", _safe_str(pdf_data.get("generated_at")), "Thread ID", _safe_str(pdf_data.get("thread_id"))],
#         ["Run ID", _safe_str(pdf_data.get("run_id")), "Report URL", _safe_str(pdf_data.get("pdf_url"))],
#         ["Download Name", _safe_str(pdf_data.get("report_download_name")), "", ""],
#     ]
#     meta_table = Table(meta_data, colWidths=[26 * mm, 62 * mm, 24 * mm, 56 * mm])
#     meta_table.setStyle(
#         TableStyle(
#             [
#                 ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
#                 ("FONTSIZE", (0, 0), (-1, -1), 8.2),
#                 ("TEXTCOLOR", (0, 0), (-1, -1), TEXT),
#                 ("VALIGN", (0, 0), (-1, -1), "TOP"),
#                 ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
#                 ("LEFTPADDING", (0, 0), (-1, -1), 0),
#                 ("RIGHTPADDING", (0, 0), (-1, -1), 8),
#                 ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
#                 ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
#             ]
#         )
#     )
#     story.append(meta_table)
#     story.append(Spacer(1, 8))

#     summary = pdf_data.get("summary", {})
#     badge_color = _risk_color(summary.get("headline_label", "Low"))
#     badge_table = Table(
#         [[Paragraph(_safe_str(summary.get("headline_label", "Unknown")), styles["SummaryBadge"])]],
#         colWidths=[42 * mm],
#     )
#     badge_table.setStyle(
#         TableStyle(
#             [
#                 ("BACKGROUND", (0, 0), (-1, -1), badge_color),
#                 ("LEFTPADDING", (0, 0), (-1, -1), 10),
#                 ("RIGHTPADDING", (0, 0), (-1, -1), 10),
#                 ("TOPPADDING", (0, 0), (-1, -1), 6),
#                 ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
#             ]
#         )
#     )

#     story.append(Paragraph("Executive Summary", styles["SectionHeading"]))
#     story.append(badge_table)
#     story.append(Spacer(1, 6))
#     story.append(Paragraph(f"<b>Primary scenario:</b> {_safe_str(summary.get('headline_scenario')).upper()}", styles["Body"]))
#     story.append(Paragraph(f"<b>Model probability:</b> {_pct(summary.get('headline_probability'))}", styles["Body"]))
#     story.append(Paragraph(_safe_str(summary.get("plain_english")), styles["Body"]))

#     story.append(Paragraph("Assessment Details", styles["SectionHeading"]))
#     location = pdf_data.get("location", {})
#     request = pdf_data.get("request", {})
#     assessment_table = _styled_table(
#         [
#             ["Field", "Value"],
#             ["Location", _safe_str(location.get("name"))],
#             ["Latitude", _safe_str(location.get("lat"))],
#             ["Longitude", _safe_str(location.get("lon"))],
#             ["Assessment Date", _safe_str(request.get("resolved_date"))],
#             ["Date Note", _safe_str(request.get("date_note"))],
#         ],
#         col_widths=[42 * mm, 128 * mm],
#     )
#     story.append(assessment_table)

#     story.append(Paragraph("Scenario Results", styles["SectionHeading"]))
#     story.append(Paragraph("All calculated scenarios are shown below for direct comparison.", styles["Muted"]))
#     scenario_rows = [["Scenario", "Risk Label", "Probability"]]
#     for row in pdf_data.get("scenario_results", []):
#         scenario_rows.append(
#             [
#                 _safe_str(row.get("scenario")).upper(),
#                 _safe_str(row.get("label")),
#                 _pct(row.get("probability")),
#             ]
#         )
#     story.append(_styled_table(scenario_rows, col_widths=[50 * mm, 50 * mm, 45 * mm]))

#     story.append(Paragraph("Scenario Analysis", styles["SectionHeading"]))
#     for item in pdf_data.get("scenario_analysis", []):
#         story.append(Paragraph(f"<b>{_safe_str(item.get('title'))}</b>", styles["Body"]))
#         story.append(Paragraph(_safe_str(item.get("body")), styles["Body"]))

#     story.append(Paragraph("Key Drivers", styles["SectionHeading"]))
#     story.append(Paragraph("Top reported features influencing the model output, with interpretation guidance.", styles["Muted"]))
#     driver_rows = [["Feature", "Observed Value", "Importance", "Explanation"]]
#     for row in pdf_data.get("top_drivers", []):
#         driver_rows.append(
#             [
#                 _safe_str(row.get("display_name")),
#                 _num(row.get("value")),
#                 f"{float(row.get('importance', 0.0)):.4f}",
#                 _safe_str(row.get("meaning")),
#             ]
#         )
#     story.append(
#         _styled_table(
#             driver_rows,
#             col_widths=[32 * mm, 25 * mm, 24 * mm, 89 * mm],
#         )
#     )

#     story.append(Paragraph("Interpretation", styles["SectionHeading"]))
#     interpretation_items = [
#         ListItem(Paragraph(_safe_str(item), styles["Body"]))
#         for item in pdf_data.get("interpretation", [])
#     ]
#     story.append(ListFlowable(interpretation_items, bulletType="bullet", leftIndent=14))

#     story.append(Paragraph("Caveats", styles["SectionHeading"]))
#     caveat_items = [
#         ListItem(Paragraph(_safe_str(item), styles["Body"]))
#         for item in pdf_data.get("caveats", [])
#     ]
#     story.append(ListFlowable(caveat_items, bulletType="bullet", leftIndent=14))

#     story.append(PageBreak())

#     story.append(Paragraph("Agentic Trace Timeline", styles["SectionHeading"]))
#     story.append(
#         Paragraph(
#             "This section summarizes the captured execution trail across orchestration, risk computation, and response generation.",
#             styles["Muted"],
#         )
#     )

#     trace_rows = [["Step", "Timestamp", "Stage", "Node", "Status", "Inputs", "Outputs"]]
#     for event in pdf_data.get("trace_timeline", []):
#         trace_rows.append(
#             [
#                 _safe_str(event.get("step")),
#                 _safe_str(event.get("timestamp")),
#                 _safe_str(event.get("stage")),
#                 _safe_str(event.get("node")),
#                 _safe_str(event.get("status")),
#                 _safe_str(event.get("input_summary")),
#                 _safe_str(event.get("output_summary")),
#             ]
#         )
#     story.append(
#         _styled_table(
#             trace_rows,
#             col_widths=[12 * mm, 30 * mm, 24 * mm, 28 * mm, 20 * mm, 34 * mm, 34 * mm],
#         )
#     )

#     story.append(Spacer(1, 10))
#     story.append(
#         Paragraph(
#             "Generated by the Flood Risk Agent demo pipeline. This document is intended for screening, interpretation, and communication support rather than emergency operations.",
#             styles["Small"],
#         )
#     )

#     doc.build(story)
#     return output_path





















# import os

# from app.core.config import settings


# def generate_pdf_report(pdfdata: dict, thread_id: str) -> str:
#     """
#     Stub PDF generator for development.

#     It just creates a minimal, mostly empty PDF file and returns its path.
#     No WeasyPrint or other native deps required.
#     """
#     reports_dir = settings.REPORTS_DIR  # e.g. "./reports"
#     os.makedirs(reports_dir, exist_ok=True)

#     output_path = os.path.join(reports_dir, f"{thread_id}.pdf")

#     # Minimal valid PDF structure (very simple, tiny file)
#     stub_pdf = b"""%PDF-1.4
# 1 0 obj
# << /Type /Catalog /Pages 2 0 R >>
# endobj
# 2 0 obj
# << /Type /Pages /Count 1 /Kids [3 0 R] >>
# endobj
# 3 0 obj
# << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>
# endobj
# xref
# 0 4
# 0000000000 65535 f 
# 0000000010 00000 n 
# 0000000053 00000 n 
# 0000000102 00000 n 
# trailer
# << /Size 4 /Root 1 0 R >>
# startxref
# 150
# %%EOF
# """

#     with open(output_path, "wb") as f:
#         f.write(stub_pdf)

#     return output_path