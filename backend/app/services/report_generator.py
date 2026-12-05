"""ReportLab PDF generator for the final INTERVIEWMATE AI evaluation report."""

from __future__ import annotations

from pathlib import Path
from typing import List
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.config import settings
from app.schemas import FinalReportResponse


PRIMARY = colors.HexColor("#1E3A8A")
ACCENT = colors.HexColor("#2563EB")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
BG_LIGHT = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
WARN_BG = colors.HexColor("#FEF3C7")
WARN_BORDER = colors.HexColor("#D97706")


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(text or "").replace("\n", "<br/>"), style)


def _kv_p(label: str, value: str, style: ParagraphStyle) -> Paragraph:
    safe_label = escape(label)
    safe_val = escape(value or "").replace("\n", "<br/>")
    return Paragraph(f"<b>{safe_label}</b> {safe_val}", style)


def generate_interview_report_pdf(report: FinalReportResponse) -> str:
    """Create a polished multi-page PDF report and return its local file path."""
    reports_dir = Path(settings.reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = (reports_dir / f"INTERVIEWMATE_REPORT_{report.session_id}.pdf").resolve()

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"INTERVIEWMATE AI Report - {report.candidate_name}",
        author="INTERVIEWMATE AI",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "IMTitle", parent=styles["Heading1"], fontSize=20, textColor=PRIMARY, spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        "IMSub", parent=styles["Normal"], fontSize=10, textColor=MUTED, spaceAfter=10
    )
    h2_style = ParagraphStyle(
        "IMH2", parent=styles["Heading2"], fontSize=13, textColor=PRIMARY, spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "IMBody", parent=styles["Normal"], fontSize=9.5, leading=13.5, textColor=SLATE, spaceAfter=4
    )
    bold_style = ParagraphStyle(
        "IMBold", parent=body_style, fontName="Helvetica-Bold", textColor=colors.HexColor("#0F172A")
    )
    disclaimer_style = ParagraphStyle(
        "IMDisclaimer", parent=styles["Normal"], fontSize=8.5, leading=12, textColor=colors.HexColor("#92400E")
    )

    story: List = []

    # Header
    story.append(_p("INTERVIEWMATE AI — Evaluation Report", title_style))
    story.append(_p("Your Personal AI Interview Coach | Local Privacy-First Practice Assessment", subtitle_style))

    # Disclaimer Callout
    disclaimer_tbl = Table([[_p(report.disclaimer, disclaimer_style)]], colWidths=[178 * mm])
    disclaimer_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WARN_BG),
                ("BOX", (0, 0), (-1, -1), 0.8, WARN_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(disclaimer_tbl)
    story.append(Spacer(1, 8))

    # Metadata Summary Table
    meta_rows = [
        [_kv_p("Candidate", "", body_style), _p(report.candidate_name, body_style),
         _kv_p("Target Role", "", body_style), _p(report.target_job_title, body_style)],
        [_kv_p("Interview Date", "", body_style), _p(report.interview_date, body_style),
         _kv_p("Duration", "", body_style), _p(report.interview_duration, body_style)],
        [_kv_p("Questions Answered", "", body_style),
         _p(f"{report.questions_answered} / {report.total_questions}", body_style),
         _kv_p("Overall Score", "", body_style),
         _kv_p(f"{report.overall_score} / 100", "", bold_style)],
    ]
    meta_tbl = Table(meta_rows, colWidths=[34 * mm, 55 * mm, 34 * mm, 55 * mm])
    meta_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), BG_LIGHT),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_tbl)

    # Competency Scorecard
    story.append(_p("Competency Breakdown (Out of 100)", h2_style))
    score_rows = [
        ["Competency Dimension", "Score (/100)"],
        ["Overall Interview Score", f"{report.overall_score}"],
        ["Technical Knowledge", f"{report.technical_knowledge_score}"],
        ["Communication & Clarity", f"{report.communication_score}"],
        ["Problem Solving & Depth", f"{report.problem_solving_score}"],
        ["Resume & Project Knowledge", f"{report.resume_project_score}"],
        ["Job Description Relevance", f"{report.jd_relevance_score}"],
        ["HR & Behavioural Performance", f"{report.hr_behavioural_score}"],
    ]
    score_tbl = Table(score_rows, colWidths=[128 * mm, 50 * mm])
    score_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
                ("ALIGN", (1, 0), (1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(score_tbl)

    # Readiness & Final Feedback
    story.append(_p("Hiring-Readiness Assessment (Practice)", h2_style))
    story.append(_p(report.hiring_readiness_assessment or "Assessment unavailable.", bold_style))
    story.append(_p("Interviewer Summary Feedback", h2_style))
    story.append(_p(report.final_interviewer_feedback or "No summary generated.", body_style))

    # Weak Areas & Study Plan
    if report.weak_technical_areas:
        story.append(_p("Weak Technical Areas Identified", h2_style))
        for area in report.weak_technical_areas:
            story.append(_p(f"• {area}", body_style))

    if report.topics_to_study:
        story.append(_p("Recommended Topics to Study", h2_style))
        for topic in report.topics_to_study:
            story.append(_p(f"• {topic}", body_style))

    if report.recommended_learning_resources:
        story.append(_p("Recommended Free Learning Resources", h2_style))
        res_rows = [["Topic", "Why It Matters", "Recommended Resource"]]
        for r in report.recommended_learning_resources:
            res_rows.append([
                _p(r.topic, body_style),
                _p(r.why_important, body_style),
                _p(r.recommended_resource, body_style),
            ])
        res_tbl = Table(res_rows, colWidths=[42 * mm, 68 * mm, 68 * mm])
        res_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(res_tbl)

    # Question-by-Question Evaluation
    story.append(_p("Question-by-Question Detailed Evaluation", h2_style))
    for item in report.question_evaluations:
        story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceBefore=6, spaceAfter=6))
        tag = "Follow-Up" if item.is_follow_up else item.question_type
        story.append(
            _p(
                f"Q{item.question_number} [{tag} | {item.difficulty} | Topic: {item.topic}] — Score: {item.score}/10",
                bold_style,
            )
        )
        story.append(_kv_p("Interviewer Question:", item.question, body_style))
        story.append(_kv_p("Your Answer:", item.candidate_answer, body_style))
        if item.strengths:
            story.append(_kv_p("Strengths:", "; ".join(item.strengths), body_style))
        if item.missing_points:
            story.append(_kv_p("Missing Points:", "; ".join(item.missing_points), body_style))
        if item.improvements:
            story.append(_kv_p("How to Improve:", "; ".join(item.improvements), body_style))
        if item.suggested_improved_answer:
            story.append(_kv_p("Stronger Example Answer:", item.suggested_improved_answer, body_style))

    doc.build(story)
    return str(pdf_path)
