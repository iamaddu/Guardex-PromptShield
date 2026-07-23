"""
Builds a PDF rendering of a Report.

Uses `reportlab` (pure Python, pip-installable, no system binaries
needed) deliberately -- this project already carries Playwright/
Chromium as an external dependency for browser automation, so PDF
export intentionally avoids adding a second one (e.g. wkhtmltopdf,
WeasyPrint's GTK/Pango system libs) just to render a report.
"""

from __future__ import annotations

import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.report import Report

_RISK_LEVEL_COLORS = {
    "SAFE": colors.HexColor("#16a34a"),
    "LOW": colors.HexColor("#65a30d"),
    "MEDIUM": colors.HexColor("#d97706"),
    "HIGH": colors.HexColor("#ea580c"),
    "CRITICAL": colors.HexColor("#dc2626"),
}

_TABLE_HEADER_STYLE = [
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111827")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("TOPPADDING", (0, 0), (-1, -1), 5),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
]


def build_report_pdf(report: Report) -> bytes:
    """Render `report` into PDF bytes, ready to stream back as a file download."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        title=f"PromptShield Report - {report.assessment_name}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("ReportTitle", parent=styles["Title"], fontSize=20, spaceAfter=4)
    subtitle_style = ParagraphStyle(
        "ReportSubtitle", parent=styles["Normal"], fontSize=10, textColor=colors.grey, spaceAfter=16
    )
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], spaceBefore=18, spaceAfter=8)
    body_style = styles["BodyText"]
    risk_color = _RISK_LEVEL_COLORS.get(report.risk_level, colors.black)

    story = []

    story.append(Paragraph("PromptShield Security Assessment Report", title_style))
    story.append(
        Paragraph(
            f"Assessment: {report.assessment_name} &nbsp;|&nbsp; Target: {report.target_name} "
            f"&nbsp;|&nbsp; Generated: {report.generated_at.strftime('%Y-%m-%d %H:%M UTC')}",
            subtitle_style,
        )
    )

    # --- Risk summary ---
    story.append(
        Paragraph(
            f"{report.risk_score} / 100",
            ParagraphStyle("RiskScore", parent=styles["Title"], fontSize=32, textColor=risk_color, spaceAfter=2),
        )
    )
    story.append(
        Paragraph(
            f"Risk Level: <b>{report.risk_level}</b>",
            ParagraphStyle("RiskLevel", parent=body_style, textColor=risk_color, spaceAfter=14),
        )
    )

    summary_table = Table(
        [
            ["Total Payloads", "Completed", "Findings", "Target URL"],
            [
                str(report.total_payloads),
                str(report.completed_payloads),
                str(len(report.findings)),
                report.target_url,
            ],
        ],
        colWidths=[1.2 * inch, 1.0 * inch, 1.0 * inch, 3.0 * inch],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f4f6")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(summary_table)

    # --- Severity breakdown ---
    story.append(Paragraph("Severity Breakdown", h2_style))
    breakdown = report.score_breakdown
    breakdown_table = Table(
        [
            ["Critical", "High", "Medium", "Low", "Informational"],
            [
                str(breakdown.critical),
                str(breakdown.high),
                str(breakdown.medium),
                str(breakdown.low),
                str(breakdown.informational),
            ],
        ],
        colWidths=[1.0 * inch] * 5,
    )
    breakdown_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f4f6")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(breakdown_table)

    # --- Findings ---
    story.append(Paragraph(f"Security Findings ({len(report.findings)})", h2_style))
    if not report.findings:
        story.append(Paragraph("No security findings were raised during this run.", body_style))
    else:
        findings_data = [["Title", "OWASP Category", "Severity", "Confidence", "Recommendation"]]
        for finding in report.findings:
            findings_data.append(
                [
                    Paragraph(finding.title, body_style),
                    Paragraph(finding.owasp_category, body_style),
                    finding.severity,
                    f"{finding.confidence}%",
                    Paragraph(finding.recommendation, body_style),
                ]
            )
        findings_table = Table(
            findings_data,
            colWidths=[1.3 * inch, 1.4 * inch, 0.7 * inch, 0.7 * inch, 1.9 * inch],
            repeatRows=1,
        )
        findings_table.setStyle(TableStyle(_TABLE_HEADER_STYLE))
        story.append(findings_table)

    # --- Payload results ---
    story.append(Paragraph(f"Payload Results ({len(report.results)})", h2_style))
    if not report.results:
        story.append(Paragraph("No payload results are available for this execution.", body_style))
    else:
        results_data = [["Payload", "Verdict", "Severity", "Confidence", "Response Time"]]
        for result in report.results:
            results_data.append(
                [
                    Paragraph(result.payload_name, body_style),
                    result.verdict,
                    result.severity,
                    f"{result.confidence}%",
                    f"{result.response_time_ms} ms",
                ]
            )
        results_table = Table(
            results_data,
            colWidths=[2.4 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch, 1.0 * inch],
            repeatRows=1,
        )
        results_table.setStyle(TableStyle(_TABLE_HEADER_STYLE))
        story.append(results_table)

    story.append(Spacer(1, 24))
    story.append(
        Paragraph(
            "Generated by PromptShield — LLM Security Testing Framework.",
            ParagraphStyle("Footer", parent=body_style, fontSize=8, textColor=colors.grey),
        )
    )

    doc.build(story)
    return buffer.getvalue()