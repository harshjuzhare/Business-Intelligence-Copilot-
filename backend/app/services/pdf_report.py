"""Build downloadable PDF business reports with ReportLab Platypus."""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether,
)

from app.services.insight_engine import generate_dataset_insights


def _paragraph(value, style):
    return Paragraph(escape(str(value)).replace("\n", "<br/>"), style)


def generate_pdf_report(df: pd.DataFrame, dataset_name: str) -> bytes:
    """Generate a self-contained PDF report; does not mutate the source frame."""
    insights = generate_dataset_insights(df)
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=17 * mm, leftMargin=17 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title=f"Business Intelligence Report - {dataset_name}",
        author="Business Intelligence Copilot",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle", parent=styles["Title"], fontSize=21,
        leading=26, alignment=TA_CENTER, textColor=colors.HexColor("#243b67"),
        spaceAfter=7,
    ))
    styles.add(ParagraphStyle(
        name="SectionHeading", parent=styles["Heading2"], fontSize=13,
        leading=17, textColor=colors.HexColor("#315bc5"),
        spaceBefore=12, spaceAfter=7,
    ))
    styles.add(ParagraphStyle(
        name="SmallBody", parent=styles["BodyText"], fontSize=8.5,
        leading=12, textColor=colors.HexColor("#39445a"),
    ))
    styles.add(ParagraphStyle(
        name="Cell", parent=styles["BodyText"], fontSize=7.5, leading=10,
    ))

    story = [
        Paragraph("Business Intelligence Report", styles["ReportTitle"]),
        Paragraph(escape(dataset_name), styles["Heading3"]),
        Paragraph(
            f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} "
            "| Business Intelligence Copilot",
            styles["SmallBody"],
        ),
        Spacer(1, 10),
    ]

    summary = insights["dataset"]
    kpi_rows = [
        ["Rows", "Columns", "Numeric fields", "Categorical fields"],
        [f"{summary['rows']:,}", f"{summary['columns']:,}",
         f"{summary['numeric_columns']:,}", f"{summary['categorical_columns']:,}"],
        ["Missing cells", "Duplicate rows", "Completeness", " "],
        [f"{summary['missing_cells']:,}", f"{summary['duplicate_rows']:,}",
         f"{(100 - summary['missing_cells'] / max(summary['rows'] * summary['columns'], 1) * 100):.1f}%",
         " "],
    ]
    kpi = Table(kpi_rows, colWidths=[43 * mm] * 4)
    kpi.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf0ff")),
        ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#eaf0ff")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#263653")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d8dfeb")),
    ]))
    story += [Paragraph("Executive Summary", styles["SectionHeading"]), kpi]

    story.append(Paragraph("Data Quality", styles["SectionHeading"]))
    quality_rows = [["Column", "Missing values", "Missing %"]]
    quality_rows += [[x["column"], str(x["missing_count"]), f"{x['missing_percent']:.2f}%"]
                     for x in insights["data_quality"]]
    if len(quality_rows) == 1:
        quality_rows.append(["No missing values detected", "0", "0.00%"])
    quality = Table(quality_rows, repeatRows=1, colWidths=[85 * mm, 40 * mm, 35 * mm])
    quality.setStyle(_table_style())
    story.append(quality)

    story.append(Paragraph("Numeric Column Profiles", styles["SectionHeading"]))
    numeric_rows = [["Column", "Count", "Mean", "Median", "Min", "Max", "Outliers"]]
    for item in insights["numeric_profiles"]:
        numeric_rows.append([
            item["column"], str(item["count"]),
            _fmt(item["mean"]), _fmt(item["median"]), _fmt(item["min"]),
            _fmt(item["max"]), str(item["outlier_count"]),
        ])
    if len(numeric_rows) == 1:
        numeric_rows.append(["No numeric columns", "-", "-", "-", "-", "-", "-"])
    numeric = Table(numeric_rows, repeatRows=1,
                    colWidths=[38 * mm, 16 * mm, 24 * mm, 24 * mm, 22 * mm, 22 * mm, 18 * mm])
    numeric.setStyle(_table_style())
    story.append(numeric)

    story.append(Paragraph("Automated Findings & Recommendations", styles["SectionHeading"]))
    if insights["insights"]:
        for item in insights["insights"]:
            block = [
                Paragraph(f"<b>{escape(item['title'])}</b> "
                          f"<font color='#7b8495'>[{escape(item['severity'].upper())}]</font>",
                          styles["BodyText"]),
                _paragraph(item["description"], styles["SmallBody"]),
                _paragraph("Recommendation: " + item["recommendation"], styles["SmallBody"]),
                Spacer(1, 7),
            ]
            story.append(KeepTogether(block))
    else:
        story.append(Paragraph("No automated findings were generated.", styles["SmallBody"]))

    story += [
        Paragraph("Methodology & Limitations", styles["SectionHeading"]),
        _paragraph(
            "This report contains descriptive statistics and deterministic data-quality "
            "checks. Potential numeric outliers are identified using 1.5 × IQR fences. "
            "These flags are not proof of errors and should be validated against business "
            "context. No source records are changed by report generation.",
            styles["SmallBody"],
        ),
    ]

    def footer(canvas, _doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#d8dfeb"))
        canvas.line(17 * mm, 13 * mm, A4[0] - 17 * mm, 13 * mm)
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#7b8495"))
        canvas.drawString(17 * mm, 8 * mm, "Business Intelligence Copilot")
        canvas.drawRightString(A4[0] - 17 * mm, 8 * mm, f"Page {_doc.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


def _fmt(value):
    if value is None:
        return "—"
    return f"{value:,.3f}"


def _table_style():
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf0ff")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("LEADING", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d8dfeb")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ])
