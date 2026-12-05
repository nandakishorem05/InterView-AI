"""Generates crisp Matplotlib diagrams and the comprehensive technical PDF guide."""

from __future__ import annotations

from pathlib import Path
from typing import List
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

DOC_DIR = Path(__file__).resolve().parent
DIAG_DIR = DOC_DIR / "diagrams"
OUT_PDF = DOC_DIR / "INTERVIEWMATE_AI_COMPLETE_TECHNICAL_GUIDE.pdf"


def _draw_box(ax, x, y, w, h, title, subtitle="", facecolor="#EEF2FF", edgecolor="#4F46E5", title_color="#1E1B4B"):
    box = mpatches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=facecolor, edgecolor=edgecolor, linewidth=1.6
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.65, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center", fontsize=7.5, color="#334155")
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=title_color)


def _draw_arrow(ax, x1, y1, x2, y2, label=""):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.5, shrinkA=2, shrinkB=2)
    )
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.025, label, ha="center", va="bottom", fontsize=7.5, color="#1E293B",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))


def generate_diagrams() -> None:
    DIAG_DIR.mkdir(parents=True, exist_ok=True)

    # 1. System Architecture Diagram
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_title("INTERVIEWMATE AI — Full Local System Architecture (Zero Paid APIs)", fontsize=12, fontweight="bold", pad=10, color="#0F172A")

    _draw_box(ax, 0.04, 0.72, 0.28, 0.20, "React 18 + Vite Frontend", "Tailwind CSS | Recharts | Axios\nBrowser Web Speech & MediaRecorder", "#EEF2FF", "#4F46E5")
    _draw_box(ax, 0.38, 0.72, 0.28, 0.20, "FastAPI Backend (Port 8000)", "REST Routes | Pydantic Validation\nCORS | File Security Guard", "#ECFDF5", "#059669", "#064E3B")
    _draw_box(ax, 0.72, 0.72, 0.24, 0.20, "Local Ollama Runtime", "http://127.0.0.1:11434\nqwen2.5:3b / llama3.2:3b", "#FFFBEB", "#D97706", "#78350F")

    _draw_box(ax, 0.04, 0.38, 0.28, 0.22, "Document & OCR Engine", "PyMuPDF (PDF) | python-docx\nTesseract OCR + Pillow Fallback", "#F8FAFC", "#475569", "#0F172A")
    _draw_box(ax, 0.38, 0.38, 0.28, 0.22, "Core AI & NLP Engines", "Resume/JD Parsers | RapidFuzz + TF-IDF\nInterviewer + Memory | Evaluator", "#EEF2FF", "#4F46E5")
    _draw_box(ax, 0.72, 0.38, 0.24, 0.22, "ReportLab PDF Engine", "Multi-page Scorecard PDF\nDownloadable Local Report", "#FDF2F8", "#DB2777", "#831843")

    _draw_box(ax, 0.20, 0.06, 0.60, 0.19, "Local Persistence & Privacy Layer (100% On-Device)", "SQLite (interviewmate.db) via SQLAlchemy ORM  +  Local Uploads & Reports Folders\nOne-Click Session & File Deletion (No External Cloud Calls)", "#F1F5F9", "#334155", "#0F172A")

    _draw_arrow(ax, 0.32, 0.82, 0.38, 0.82, "HTTP/JSON")
    _draw_arrow(ax, 0.66, 0.82, 0.72, 0.82, "/api/chat")
    _draw_arrow(ax, 0.38, 0.74, 0.25, 0.60, "Extract")
    _draw_arrow(ax, 0.52, 0.72, 0.52, 0.60, "Orchestrate")
    _draw_arrow(ax, 0.66, 0.74, 0.80, 0.60, "Export")
    _draw_arrow(ax, 0.52, 0.38, 0.52, 0.25, "Persist State")
    plt.tight_layout()
    plt.savefig(DIAG_DIR / "system_architecture.png", dpi=200)
    plt.close()

    # 2. Workflow Pipeline Diagram
    fig, ax = plt.subplots(figsize=(10, 3.8), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_title("End-to-End Candidate & AI Workflow Pipeline", fontsize=12, fontweight="bold", pad=8, color="#0F172A")

    steps = [
        ("1. Upload Resume", "PDF/DOCX + OCR\nMagic-byte Check"),
        ("2. Target JD", "Paste Text or\nPDF/DOCX Upload"),
        ("3. Match & Brief", "Skills + Projects\nTF-IDF & Gaps"),
        ("4. Configure", "Type, Difficulty\nCount & Style"),
        ("5. Live Interview", "Adaptive Turns &\nFollow-Up Memory"),
        ("6. Report & PDF", "6 Sub-scores (/100)\nStudy Roadmap"),
    ]
    w = 0.135
    gap = 0.025
    start_x = 0.03
    for idx, (t, sub) in enumerate(steps):
        x = start_x + idx * (w + gap)
        _draw_box(ax, x, 0.30, w, 0.44, t, sub, "#EEF2FF" if idx % 2 == 0 else "#ECFDF5", "#4F46E5" if idx % 2 == 0 else "#059669")
        if idx < len(steps) - 1:
            _draw_arrow(ax, x + w, 0.52, x + w + gap, 0.52)

    plt.tight_layout()
    plt.savefig(DIAG_DIR / "workflow_pipeline.png", dpi=200)
    plt.close()

    # 3. Interviewer Decision & Memory State Machine
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_title("Human-Like Interviewer Decision & Memory Loop", fontsize=12, fontweight="bold", pad=8, color="#0F172A")

    _draw_box(ax, 0.04, 0.65, 0.24, 0.22, "Turn 0: Opening", "Warm Greeting + Intro\n1st Tailored Question", "#ECFDF5", "#059669", "#064E3B")
    _draw_box(ax, 0.38, 0.65, 0.26, 0.22, "Candidate Answer", "Text or Voice Transcript\nEvaluated Silently (/10)", "#EEF2FF", "#4F46E5")
    _draw_box(ax, 0.72, 0.65, 0.24, 0.22, "Memory & Context", "Claims, Gaps, Covered\nAdaptive Difficulty", "#FFFBEB", "#D97706", "#78350F")

    _draw_box(ax, 0.05, 0.14, 0.26, 0.26, "Follow-Up / Clarify", "Brief or Vague Answer?\nDrill into Why/How", "#F8FAFC", "#4F46E5")
    _draw_box(ax, 0.37, 0.14, 0.26, 0.26, "Challenge / Next Topic", "Wrong Claim -> Challenge\nMax Follow-Ups -> Next Topic", "#F8FAFC", "#059669")
    _draw_box(ax, 0.69, 0.14, 0.26, 0.26, "Natural Closing", "Question/Time Limit Hit\nThank & Generate Report", "#FDF2F8", "#DB2777", "#831843")

    _draw_arrow(ax, 0.28, 0.76, 0.38, 0.76, "Wait Answer")
    _draw_arrow(ax, 0.64, 0.76, 0.72, 0.76, "Update")
    _draw_arrow(ax, 0.78, 0.65, 0.22, 0.40, "Vague")
    _draw_arrow(ax, 0.82, 0.65, 0.50, 0.40, "Thread Done")
    _draw_arrow(ax, 0.88, 0.65, 0.82, 0.40, "Limit Hit")
    _draw_arrow(ax, 0.18, 0.40, 0.45, 0.65, "Next Turn")
    _draw_arrow(ax, 0.50, 0.40, 0.51, 0.65, "Next Turn")
    plt.tight_layout()
    plt.savefig(DIAG_DIR / "interviewer_state_machine.png", dpi=200)
    plt.close()

    # 4. Database ER Diagram
    fig, ax = plt.subplots(figsize=(10, 4.6), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_title("SQLite Database Entity-Relationship Design (SQLAlchemy ORM)", fontsize=12, fontweight="bold", pad=8, color="#0F172A")

    _draw_box(ax, 0.36, 0.65, 0.28, 0.26, "interview_sessions", "PK: id (UUID) | status\ncandidate_name, target_job_title\nconfig, compatibility_json, memory_state_json", "#EEF2FF", "#4F46E5")
    _draw_box(ax, 0.04, 0.65, 0.24, 0.24, "resumes (1:1)", "PK: id | FK: session_id\nfilename, file_type, page_count\nused_ocr, extracted_text, parsed_data_json", "#ECFDF5", "#059669")
    _draw_box(ax, 0.72, 0.65, 0.24, 0.24, "job_descriptions (1:1)", "PK: id | FK: session_id\nsource_type, raw_text\nparsed_data_json", "#ECFDF5", "#059669")

    _draw_box(ax, 0.08, 0.12, 0.26, 0.28, "interview_turns (1:N)", "PK: id | FK: session_id\nturn_index, question_number\ninterviewer_message, topic, difficulty\ncandidate_answer, internal_evaluation_json", "#FFFBEB", "#D97706")
    _draw_box(ax, 0.39, 0.12, 0.24, 0.28, "answer_evaluations (1:1)", "PK: id | FK: turn_id\nscore, technical_correctness, relevance\nclarity, depth, practical, communication\nstrengths_json, stronger_answer_example", "#F8FAFC", "#475569")
    _draw_box(ax, 0.69, 0.12, 0.26, 0.28, "interview_reports (1:1)", "PK: id | FK: session_id\noverall_score, 6 dimension scores\nreport_data_json, pdf_filepath", "#FDF2F8", "#DB2777")

    _draw_arrow(ax, 0.36, 0.77, 0.28, 0.77, "1:1")
    _draw_arrow(ax, 0.64, 0.77, 0.72, 0.77, "1:1")
    _draw_arrow(ax, 0.42, 0.65, 0.23, 0.40, "1:N")
    _draw_arrow(ax, 0.34, 0.26, 0.39, 0.26, "1:1")
    _draw_arrow(ax, 0.58, 0.65, 0.80, 0.40, "1:1")
    plt.tight_layout()
    plt.savefig(DIAG_DIR / "database_er_diagram.png", dpi=200)
    plt.close()


def _styles():
    base = getSampleStyleSheet()
    return {
        "cover_title": ParagraphStyle("CTitle", parent=base["Title"], fontSize=24, leading=29, textColor=colors.HexColor("#1E3A8A"), spaceAfter=8),
        "cover_sub": ParagraphStyle("CSub", parent=base["Normal"], fontSize=12, leading=17, textColor=colors.HexColor("#334155"), spaceAfter=14),
        "h1": ParagraphStyle("H1", parent=base["Heading1"], fontSize=15, leading=19, textColor=colors.HexColor("#1E3A8A"), spaceBefore=14, spaceAfter=6),
        "h2": ParagraphStyle("H2", parent=base["Heading2"], fontSize=12, leading=15, textColor=colors.HexColor("#2563EB"), spaceBefore=10, spaceAfter=4),
        "body": ParagraphStyle("Body", parent=base["Normal"], fontSize=9.6, leading=14, textColor=colors.HexColor("#1E293B"), spaceAfter=5),
        "bullet": ParagraphStyle("Bullet", parent=base["Normal"], fontSize=9.5, leading=13.5, leftIndent=12, textColor=colors.HexColor("#1E293B"), spaceAfter=3),
        "code": ParagraphStyle("Code", parent=base["Code"], fontName="Courier", fontSize=8.3, leading=11.5, backColor=colors.HexColor("#F1F5F9"), textColor=colors.HexColor("#0F172A"), leftIndent=6, rightIndent=6, spaceBefore=3, spaceAfter=6),
        "cell": ParagraphStyle("Cell", parent=base["Normal"], fontSize=8.4, leading=11.5, textColor=colors.HexColor("#1E293B")),
    }


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)


def _table(rows: List[List[str]], widths_mm: List[float], st: dict) -> Table:
    formatted = []
    for r_idx, row in enumerate(rows):
        formatted.append([
            Paragraph(f"<b>{escape(str(c))}</b>" if r_idx == 0 else escape(str(c)),
                      ParagraphStyle("TH" if r_idx == 0 else "TD", parent=st["cell"],
                                     textColor=colors.white if r_idx == 0 else colors.HexColor("#1E293B")))
            for c in row
        ])
    t = Table(formatted, colWidths=[w * mm for w in widths_mm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def _img(path: Path, width_mm: float = 174) -> RLImage:
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        w, h = im.size
    ratio = h / float(w)
    return RLImage(str(path), width=width_mm * mm, height=(width_mm * ratio) * mm)


def build_pdf_guide() -> None:
    generate_diagrams()
    st = _styles()

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="INTERVIEWMATE AI — Complete Technical Learning & Architecture Guide",
        author="INTERVIEWMATE AI Engineering Documentation",
    )

    story: List = []

    # COVER PAGE
    story.append(Spacer(1, 18 * mm))
    story.append(_p("INTERVIEWMATE AI", st["cover_title"]))
    story.append(_p("<b>Your Personal AI Interview Coach</b><br/>Complete Technical Learning, Architecture &amp; Implementation Guide", st["cover_sub"]))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#4F46E5"), spaceAfter=12))
    story.append(_p(
        "This comprehensive guide documents every layer of <b>INTERVIEWMATE AI</b> — a 100% free, locally running, "
        "zero-paid-API AI Interview Simulator built for Windows 11. It is written both as an engineering reference "
        "and as a clear learning manual so a BCA graduate or junior developer can confidently explain every tool, "
        "algorithm, prompt, database table, and design decision in a company code review or technical viva.",
        st["body"],
    ))
    story.append(Spacer(1, 6))
    story.append(_table([
        ["Attribute", "Specification in Final Implementation"],
        ["Project Name & Tagline", "INTERVIEWMATE AI — Your Personal AI Interview Coach"],
        ["Target OS & Cost Model", "Windows 11 Local Execution | Zero Paid APIs | 100% Open-Source Stack"],
        ["Frontend Stack", "React 18.3.1, Vite 5/6, Tailwind CSS 3.4.17, Axios 1.7.9, React Router 6.28.0, Recharts 2.15.0, Lucide React"],
        ["Backend Stack", "Python 3.13, FastAPI 0.115.0, Uvicorn 0.30.0, Pydantic 2.14.0, SQLAlchemy 2.1.9, SQLite"],
        ["Local AI Runtime & Default Model", "Ollama (http://127.0.0.1:11434) running qwen2.5:3b (quantized ~1.9 GB default) or llama3.2:3b / qwen2.5:7b"],
        ["Document & OCR Processing", "PyMuPDF (fitz) 1.27.2.3, python-docx 1.2.0, pytesseract 0.3.13, Pillow 12.2.0, Tesseract OCR (optional)"],
        ["NLP Matching & PDF Export", "RapidFuzz 3.14.6, scikit-learn 1.6.1 (TF-IDF Cosine Similarity), ReportLab 5.0.1, Matplotlib 3.10.1"],
        ["Testing Frameworks", "Pytest 9.2.0 (Backend API, Engines, PDF & DB tests) + Vitest 2.1.8 (Frontend tests)"],
    ], [56, 120], st))
    story.append(PageBreak())

    # 1 & 2. OVERVIEW & WHAT AN AI INTERVIEW SIMULATOR IS
    story.append(_p("1. Project Overview", st["h1"]))
    story.append(_p(
        "INTERVIEWMATE AI is a local full-stack web application that simulates a realistic 1-on-1 human job interview. "
        "Unlike static quiz apps or generic chatbots, it ingests the candidate's actual resume (PDF or DOCX) and target "
        "job description (pasted text or PDF/DOCX), analyzes projects and skill gaps, conducts a stateful multi-turn "
        "interview with dynamic follow-up questions, evaluates every answer semantically, and exports a multi-page PDF scorecard.",
        st["body"],
    ))

    story.append(_p("2. What an AI Interview Simulator Is", st["h1"]))
    story.append(_p(
        "An AI Interview Simulator combines document intelligence (parsing resumes and job requirements), conversational "
        "state management (remembering claims, mistakes, and follow-up depth), and rubric-based natural language evaluation. "
        "In INTERVIEWMATE AI, deterministic Python algorithms handle file validation, skill overlap, and score aggregation, "
        "while a locally hosted Large Language Model (LLM) handles semantic comprehension, human-like follow-ups, and feedback.",
        st["body"],
    ))

    # 3 & 4. FULL ARCHITECTURE & APPLICATION WORKFLOW
    story.append(_p("3. Full System Architecture", st["h1"]))
    story.append(_p(
        "The application uses a decoupled three-tier local architecture: (1) React Single-Page Application running on Vite, "
        "(2) FastAPI REST backend with modular service engines and SQLite persistence, and (3) Ollama serving quantized open-source "
        "LLMs over localhost HTTP. All personal resumes and reports stay strictly on the user's Windows machine.",
        st["body"],
    ))
    story.append(_img(DIAG_DIR / "system_architecture.png"))
    story.append(Spacer(1, 6))

    story.append(_p("4. Application Workflow", st["h1"]))
    story.append(_p(
        "The user progresses through five structured stages before receiving their final report: "
        "(1) Resume Upload & Extraction, (2) Job Description Upload/Paste, (3) Grounded Resume & Project Analysis, "
        "(4) Job Compatibility & Gap Analysis, and (5) Interview Configuration & Live Adaptive Interview.",
        st["body"],
    ))
    story.append(_img(DIAG_DIR / "workflow_pipeline.png"))
    story.append(PageBreak())

    # 5 & 6. FRONTEND & BACKEND ARCHITECTURE
    story.append(_p("5. Frontend Architecture", st["h1"]))
    story.append(_p(
        "The frontend resides in <b>frontend/src/</b> and uses React 18 functional components with hooks, React Router "
        "for navigating between the Interview Workspace (<code>/</code>) and Session History (<code>/history</code>), "
        "Axios (<code>src/api/client.js</code>) for REST calls with structured error extraction, Tailwind CSS for responsive SaaS styling, "
        "and Recharts for Radar and Horizontal Bar competency charts.",
        st["body"],
    ))
    for item in [
        "<b>Navbar.jsx &amp; OllamaStatusBanner.jsx:</b> Live Ollama health indicator, model switcher dropdown, and Windows recovery instructions.",
        "<b>UploadStep.jsx:</b> Validates and uploads PDF/DOCX resumes and pasted or file-based job descriptions.",
        "<b>AnalysisStep.jsx:</b> Displays extracted projects, skills, compatibility percentage, missing skills, and interview configuration controls.",
        "<b>InterviewRoom.jsx:</b> Real-time chat thread, question counter, progress bar, live elapsed timer, optional voice controls, and End Interview button.",
        "<b>ReportView.jsx &amp; SessionHistory.jsx:</b> Practice disclaimer, Recharts visualizations, question-by-question breakdown, PDF download, and privacy delete.",
    ]:
        story.append(_p(f"• {item}", st["bullet"]))

    story.append(_p("6. Backend Architecture", st["h1"]))
    story.append(_p(
        "The backend resides in <b>backend/app/</b> and separates HTTP routing (<code>api/</code>), data schemas (<code>schemas.py</code>), "
        "ORM models (<code>models.py</code>), prompt templates (<code>prompts/templates.py</code>), and nine specialized engines (<code>services/</code>):",
        st["body"],
    ))
    story.append(_table([
        ["Backend Engine Module", "Primary Responsibility"],
        ["resume_extractor.py", "File validation (extension, size, magic bytes), PyMuPDF text extraction, python-docx parsing, Tesseract OCR fallback."],
        ["resume_parser.py", "Deterministic skill & name heuristics + grounded LLM parsing of projects, experience, and limitations."],
        ["jd_parser.py", "Validates JD text/file and extracts required skills, preferred skills, responsibilities, and tools."],
        ["compatibility_engine.py", "RapidFuzz alias matching + scikit-learn TF-IDF similarity + LLM gap analysis & private interviewer brief."],
        ["question_generator.py", "Builds balanced topic blueprints based on Interview Type (Technical, HR, Behavioural, Mixed)."],
        ["conversation_manager.py", "Tracks difficulty adaptation, candidate claims, gaps, covered topics, and sliding-window context."],
        ["interviewer_engine.py", "Generates Turn 0 greeting + dynamic follow-ups, clarifications, challenges, and natural closing."],
        ["evaluation_engine.py", "Evaluates each answer semantically across 6 dimensions and computes final /100 scores."],
        ["report_generator.py", "Builds multi-page styled PDF evaluation reports using ReportLab."],
    ], [48, 128], st))

    # 7, 8, 9, 10. DOCUMENT EXTRACTION, OCR, PARSING & JD ANALYSIS
    story.append(_p("7. How Resume Parsing Works", st["h1"]))
    story.append(_p(
        "Resume parsing uses a <b>hybrid deterministic + LLM pipeline</b> in <code>resume_parser.py</code>. First, regex patterns "
        "scan for 50+ canonical technical skills and infer candidate names while redacting email/phone PII from diagnostic logs. "
        "Next, the bounded text is passed to the local LLM with <code>RESUME_PARSER_SYSTEM_PROMPT</code>, which strictly prohibits inventing "
        "facts not in the resume and extracts deep project attributes: problem solved, technologies, contribution, implementation details, "
        "technical concepts, possible limitations, and sample interviewer questions.",
        st["body"],
    ))

    story.append(_p("8. How PDF and DOCX Extraction Work", st["h1"]))
    story.append(_p(
        "In <code>resume_extractor.py</code>, every upload first passes <code>validate_upload()</code> (allowing only <code>.pdf</code> and "
        "<code>.docx</code> under 10 MB, verifying binary headers <code>%PDF</code> for PDF and <code>PK\\x03\\x04</code> ZIP container for DOCX). "
        "PDFs are opened in memory with PyMuPDF (<code>fitz.open</code>), checking encryption and iterating over all pages for multi-page extraction. "
        "DOCX files are parsed with <code>python-docx</code> across both paragraphs and table cells (since many modern resumes format skills inside tables).",
        st["body"],
    ))

    story.append(_p("9. How OCR Works (Scanned PDF Fallback)", st["h1"]))
    story.append(_p(
        "After extracting PDF text, <code>_is_text_readable()</code> checks whether at least 60 alphanumeric characters and 12 words exist. "
        "If not, the PDF is likely a scanned image. <code>_extract_pdf_with_ocr()</code> renders each page to a 220-DPI PNG pixmap via PyMuPDF, "
        "loads it into Pillow (<code>PIL.Image</code>), and runs local <b>Tesseract OCR</b> via <code>pytesseract.image_to_string()</code>. "
        "If Tesseract is not installed on Windows, the backend returns a clear <code>SCANNED_PDF_OCR_UNAVAILABLE</code> error with recovery steps.",
        st["body"],
    ))

    story.append(_p("10. How Job Descriptions Are Analysed", st["h1"]))
    story.append(_p(
        "Candidates can either paste JD text or upload a PDF/DOCX JD. <code>jd_parser.py</code> validates minimum length (30 chars), extracts "
        "deterministic tool keywords, and uses the LLM to extract <code>job_title</code>, <code>required_skills</code>, <code>preferred_skills</code>, "
        "<code>experience_requirements</code>, <code>responsibilities</code>, and <code>education_requirements</code>. Then <code>compatibility_engine.py</code> "
        "normalizes aliases (e.g., <code>sklearn</code> -&gt; <code>scikit-learn</code>), computes fuzzy matching via RapidFuzz (>=88% token_set_ratio) "
        "and TF-IDF cosine similarity via scikit-learn, and generates a private interviewer briefing kept hidden from the candidate.",
        st["body"],
    ))
    story.append(PageBreak())

    # 11, 12, 13, 14. LOCAL LLM, OLLAMA, MODEL SELECTION & HARDWARE
    story.append(_p("11. How the Local LLM Works", st["h1"]))
    story.append(_p(
        "Large Language Models predict tokens autoregressively using Transformer neural networks. Running an LLM locally means "
        "weights are loaded into your Windows PC's RAM/VRAM in quantized GGUF format (4-bit integer weights, reducing memory by ~4x "
        "with minimal accuracy loss). Our backend sends JSON chat requests to Ollama's local REST endpoint <code>/api/chat</code> "
        "with <code>format: 'json'</code> and validates every reply with Pydantic schemas.",
        st["body"],
    ))

    story.append(_p("12. What Ollama Is and Why It Is Used", st["h1"]))
    story.append(_p(
        "<b>Ollama</b> is a free, open-source local LLM runner built on <code>llama.cpp</code>. It manages model downloads, GGUF quantization, "
        "CPU/GPU offloading, and exposes an easy local HTTP API on port 11434. We use Ollama instead of raw PyTorch Hugging Face loading "
        "because Ollama runs smoothly on typical 8-16 GB Windows laptops without manual CUDA compilation.",
        st["body"],
    ))

    story.append(_p("13. Which AI Model Is Selected and Why", st["h1"]))
    story.append(_p(
        "The default model is <b>qwen2.5:3b</b> (Alibaba's Qwen 2.5 3-Billion parameter instruction model, 4-bit quantized). "
        "It was chosen because 3B models fit comfortably in 8 GB RAM (~1.9 GB weights), respond rapidly even on CPU, and Qwen 2.5 "
        "exhibits exceptionally reliable structured JSON compliance compared to older small models. Users with 16 GB RAM can switch "
        "in the UI dropdown to <code>qwen2.5:7b</code> or <code>llama3.1:8b</code>.",
        st["body"],
    ))

    story.append(_p("14. Model Size and Hardware Requirements", st["h1"]))
    story.append(_table([
        ["Ollama Model", "Download Size", "Min System RAM", "Recommended Use Case"],
        ["qwen2.5:3b (Default)", "~1.9 GB", "8 GB RAM", "Best speed-to-JSON-accuracy balance on standard Windows laptops"],
        ["llama3.2:3b", "~2.0 GB", "8 GB RAM", "Smooth conversational English fluency on CPU-only PCs"],
        ["qwen2.5:7b", "~4.7 GB", "16 GB RAM", "Deeper technical follow-ups and subtle bug detection"],
        ["llama3.1:8b", "~4.9 GB", "16 GB RAM", "Strong overall technical + behavioural simulation (GPU ideal)"],
    ], [42, 28, 30, 76], st))

    # 15, 16, 17, 18. PROMPT ENGINEERING, QUESTIONS, FOLLOW-UPS, MEMORY
    story.append(_p("15. How Prompt Engineering Works", st["h1"]))
    story.append(_p(
        "All prompts live in <code>backend/app/prompts/templates.py</code>. Each prompt defines: (1) a clear persona and role, "
        "(2) strict grounding rules (never fabricate resume claims, never leak hidden evaluation notes), (3) behavioral decision rules, "
        "and (4) an explicit JSON schema. In <code>llm_client.py</code>, if a local model produces malformed JSON or misses a field, "
        "<code>generate_json()</code> automatically captures the Pydantic <code>ValidationError</code> and retries up to 2 times with a repair prompt.",
        st["body"],
    ))

    story.append(_p("16. How the Interviewer Generates Questions", st["h1"]))
    story.append(_p(
        "Before Turn 0, <code>question_generator.py</code> creates a personalized blueprint matching the candidate's selected "
        "<code>interview_type</code> (Technical, HR, Behavioural STAR, or Mixed) using extracted Resume Projects, JD Required Skills, "
        "Compatibility Struggle Areas, and Behavioural/HR prompts. On Turn 0, <code>generate_opening_turn()</code> greets the candidate "
        "by name, introduces the format, and asks Question 1.",
        st["body"],
    ))

    story.append(_p("17. How Follow-Up Questions Are Generated", st["h1"]))
    story.append(_p(
        "When the candidate submits an answer, <code>generate_next_turn()</code> inspects the latest answer alongside the active topic thread. "
        "If the answer is brief or vague (e.g., <i>'I used machine learning'</i>) and <code>followup_count &lt; 2</code>, the interviewer drills deeper "
        "(e.g., asking which algorithm was chosen over alternatives, how categorical features were encoded, or which metrics were tracked). "
        "Incorrect statements trigger a polite challenge without giving away the answer.",
        st["body"],
    ))
    story.append(_img(DIAG_DIR / "interviewer_state_machine.png"))
    story.append(Spacer(1, 4))

    story.append(_p("18. How Conversational Memory Works", st["h1"]))
    story.append(_p(
        "<code>conversation_manager.py</code> persists a JSON memory state (<code>memory_state_json</code>) on each session: "
        "<code>current_difficulty</code> (steps up after 2 consecutive strong answers, steps down after 2 weak answers), "
        "<code>covered_topics</code> (prevents repetition), <code>candidate_claims</code>, <code>mistakes_or_gaps</code>, and "
        "<code>active_thread</code>. To fit safely within a 4096-token local context window on 15-20 question interviews, "
        "<code>build_conversation_context()</code> summarizes older turns concisely while keeping the most recent 6 turns verbatim.",
        st["body"],
    ))

    # 19, 20, 21, 22. EVALUATION, SCORING, VOICE INPUT & TTS
    story.append(_p("19. How Candidate Answers Are Evaluated", st["h1"]))
    story.append(_p(
        "Each answer is evaluated silently in the background by <code>evaluate_single_answer()</code> and stored in the "
        "<code>answer_evaluations</code> table (never shown during the live chat). The evaluator grades semantic meaning rather than "
        "keywords across six 0-10 dimensions: <i>Technical Correctness, Relevance, Clarity, Depth, Practical Knowledge, and Communication</i>, "
        "returning strengths, missing points, improvements, and a tailored stronger example answer.",
        st["body"],
    ))

    story.append(_p("20. How Scores Are Calculated", st["h1"]))
    story.append(_p(
        "<code>compute_dimension_scores()</code> converts the 0-10 rubric averages into deterministic 0-100 report scores:<br/>"
        "• <b>Overall Score:</b> mean(turn.score) × 10<br/>"
        "• <b>Technical Knowledge:</b> mean(technical_correctness) × 10<br/>"
        "• <b>Communication:</b> mean((communication + clarity) / 2) × 10<br/>"
        "• <b>Problem Solving:</b> mean((depth + practical_knowledge) / 2) × 10<br/>"
        "• <b>Resume-Project &amp; HR/Behavioural Scores:</b> averages filtered by matching question categories (with safe fallback).",
        st["body"],
    ))

    story.append(_p("21. How Voice Input Works (Optional, Free)", st["h1"]))
    story.append(_p(
        "Voice Mode is optional and disabled by default so Text Mode always works reliably. When enabled in Chrome or Edge on Windows 11, "
        "<code>useVoiceControls.js</code> uses the browser's <code>MediaRecorder</code> API and free Web Speech API (<code>SpeechRecognition</code>) "
        "to transcribe speech live into the editable answer box—letting candidates review or correct words before submitting. If optional "
        "<code>faster-whisper</code> is installed on the backend, stopping recording also posts the audio blob to <code>POST /api/voice/transcribe</code>.",
        st["body"],
    ))

    story.append(_p("22. How Text-to-Speech Works (Optional, Free)", st["h1"]))
    story.append(_p(
        "When Voice Mode is toggled ON, <code>InterviewRoom.jsx</code> automatically speaks each new interviewer message aloud using the "
        "zero-cost browser-native <code>window.speechSynthesis</code> API (powered locally by Windows 11 speech voices), with Play/Stop controls.",
        st["body"],
    ))
    story.append(PageBreak())

    # 23 & 24. DATABASE DESIGN & API ENDPOINTS
    story.append(_p("23. Database Design", st["h1"]))
    story.append(_p(
        "INTERVIEWMATE AI uses local SQLite (<code>backend/data/interviewmate.db</code>) managed via SQLAlchemy 2.1.9 ORM with cascade deletion across six tables:",
        st["body"],
    ))
    story.append(_img(DIAG_DIR / "database_er_diagram.png"))
    story.append(Spacer(1, 6))

    story.append(_p("24. API Endpoints", st["h1"]))
    story.append(_table([
        ["Method & Path", "Purpose"],
        ["GET /api/health &amp; GET /api/health/ai", "Backend liveness check and live Ollama model/connection diagnostics."],
        ["POST /api/sessions", "Create a new interview session UUID."],
        ["POST /api/sessions/{id}/resume", "Upload PDF/DOCX resume, extract text (+OCR fallback), parse into JSON."],
        ["POST /api/sessions/{id}/jd", "Submit pasted JD text or PDF/DOCX JD file and parse requirements."],
        ["POST /api/sessions/{id}/analyze-compatibility", "Run deterministic + LLM compatibility match and create private brief."],
        ["POST /api/sessions/{id}/configure &amp; /start", "Save interview config and generate Turn 0 greeting + Question 1."],
        ["POST /api/sessions/{id}/answer &amp; /end", "Submit answer, evaluate silently, generate adaptive next turn or end."],
        ["POST /api/sessions/{id}/report &amp; /report/pdf", "Synthesize final report JSON and download multi-page ReportLab PDF."],
        ["GET /api/sessions &amp; DELETE /api/sessions/{id}", "List sessions or permanently delete DB records + local files."],
        ["GET /api/voice/capabilities &amp; POST /api/voice/transcribe", "Check local voice capabilities or run optional faster-whisper STT."],
    ], [66, 110], st))

    # 25 & 26. SECURITY/PRIVACY & TESTING METHODOLOGY
    story.append(_p("25. Security and Privacy", st["h1"]))
    for bullet in [
        "<b>Zero External Data Transmission:</b> Resumes, JDs, and transcripts never leave localhost.",
        "<b>Upload Hardening:</b> Strict <code>.pdf</code>/<code>.docx</code> extension allowlist, 10 MB limit, binary magic-byte checks, and regex filename sanitization preventing path traversal.",
        "<b>Secret &amp; Log Hygiene:</b> No hardcoded API keys; <code>redact_pii_for_logs()</code> strips emails/phones before any log output.",
        "<b>Private Reasoning Isolation:</b> <code>private_interviewer_brief</code> and <code>internal_evaluation_json</code> are stripped from candidate-facing endpoints.",
        "<b>Right to Delete:</b> <code>DELETE /api/sessions/{id}</code> cascades all DB rows and unlinks uploaded resumes, JDs, and PDFs from disk.",
    ]:
        story.append(_p(f"• {bullet}", st["bullet"]))

    story.append(_p("26. Testing Methodology", st["h1"]))
    story.append(_p(
        "The project uses <b>Pytest 9.2.0</b> for backend unit + FastAPI <code>TestClient</code> integration tests and <b>Vitest 2.1.8</b> "
        "for frontend logic tests. In Pytest, FastAPI <code>dependency_overrides</code> injects an isolated temporary SQLite database and a "
        "deterministic <code>MockLLMClient</code> so all extraction, compatibility, multi-turn follow-ups, scoring, PDF generation, and deletion "
        "flows run cleanly in seconds without requiring a live 2 GB model download in CI, alongside dedicated tests verifying Ollama offline error recovery.",
        st["body"],
    ))

    # 27, 28, 29, 30. INSTALLATION, WINDOWS RUN, TROUBLESHOOTING, FOLDER STRUCTURE
    story.append(_p("27. Installation Instructions &amp; 28. Running on Windows 11", st["h1"]))
    story.append(_p(
        "1. Install Python 3.11+, Node.js 18+, and Ollama (https://ollama.com/download).<br/>"
        "2. Run <code>scripts\\setup_windows.bat</code> (creates <code>backend\\.venv</code>, installs Python &amp; npm packages, creates <code>.env</code>, generates sample test documents, and pulls <code>qwen2.5:3b</code>).<br/>"
        "3. Start Ollama (<code>ollama serve</code>), launch <code>scripts\\start_backend.bat</code>, then launch <code>scripts\\start_frontend.bat</code>.<br/>"
        "4. Open <code>http://localhost:5173</code> in Microsoft Edge or Google Chrome.",
        st["body"],
    ))

    story.append(_p("29. Troubleshooting Guide", st["h1"]))
    story.append(_table([
        ["Symptom / Error Code", "Cause &amp; Exact Fix"],
        ["OLLAMA_NOT_RUNNING", "Ollama service is stopped. Start Ollama from Windows Start Menu or run `ollama serve`."],
        ["MODEL_NOT_DOWNLOADED", "Configured model not pulled. Run `ollama pull qwen2.5:3b` and click Re-check Local AI."],
        ["SCANNED_PDF_OCR_UNAVAILABLE", "Resume is an image-only PDF and Tesseract isn't installed. Install Tesseract OCR or export text PDF/DOCX."],
        ["BACKEND_UNAVAILABLE", "FastAPI server on port 8000 is not running. Execute `scripts\\start_backend.bat`."],
        ["Microphone permission denied", "Browser blocked mic access. Allow mic in site permissions or switch to Text Mode."],
    ], [56, 120], st))

    story.append(_p("30. Project Folder Structure", st["h1"]))
    story.append(Paragraph(
        "INTERVIEWMATE_AI/<br/>"
        "├── backend/ (app/api/, app/services/, app/prompts/, app/models.py, schemas.py, main.py, requirements.txt)<br/>"
        "├── frontend/ (src/components/, src/hooks/, src/api/client.js, App.jsx, package.json, tailwind.config.js)<br/>"
        "├── documentation/ (generate_guide.py, diagrams/*.png, ARCHITECTURE.md, INTERVIEWMATE_AI_COMPLETE_TECHNICAL_GUIDE.pdf)<br/>"
        "├── tests/ (conftest.py, sample_data/, test_resume_extractor.py, test_parsers_and_compatibility.py, ...)<br/>"
        "└── scripts/ (setup_windows.ps1, setup_windows.bat, start_backend.bat, start_frontend.bat, generate_sample_docs.py)",
        st["code"],
    ))
    story.append(PageBreak())

    # 31, 32, 33, 34. COMPLETE TECHNOLOGY REFERENCE & LICENCES
    story.append(_p("31 &amp; 32. Every Library, Framework &amp; Tool Explained", st["h1"]))
    story.append(_p(
        "The table below documents every core technology used in INTERVIEWMATE AI — what it is, why and where it is used, "
        "how it works, cost/licence, execution locality, and key alternatives.",
        st["body"],
    ))
    story.append(_table([
        ["Technology (Version)", "What It Is &amp; Purpose / Where Used", "How It Works", "Free / Local / Licence", "Alternatives"],
        ["React (18.3.1) + Vite", "Component UI library &amp; fast dev bundler for the entire dashboard (frontend/src/).", "Virtual DOM reactivity + ES module HMR dev server.", "Free / Local / MIT", "Vue 3, Svelte, Next.js"],
        ["Tailwind CSS (3.4.17)", "Utility-first CSS framework for clean SaaS styling across all components.", "Scans JSX classes and compiles minimal CSS.", "Free / Local / MIT", "Bootstrap, MUI, Chakra"],
        ["Axios (1.7.9)", "HTTP client in src/api/client.js for API requests &amp; file uploads.", "Wraps XMLHttpRequest/Fetch with interceptors &amp; timeouts.", "Free / Local / MIT", "Fetch API, TanStack Query"],
        ["React Router (6.28.0)", "Client-side routing between Interview Workspace and Session History.", "History API state updates without full reloads.", "Free / Local / MIT", "TanStack Router"],
        ["Recharts (2.15.0)", "SVG charting library rendering Radar &amp; Bar competency charts in ReportView.", "Declarative React chart components backed by D3.", "Free / Local / MIT", "Chart.js, ECharts"],
        ["FastAPI (0.115.0) + Uvicorn", "Async Python web API framework &amp; ASGI server serving backend routes.", "Type-annotated endpoints with automatic OpenAPI &amp; Pydantic.", "Free / Local / MIT &amp; BSD", "Flask, Django Ninja"],
        ["Pydantic (2.14.0)", "Data validation &amp; strict LLM JSON schema enforcement (schemas.py).", "Validates dicts against Python type annotations at runtime.", "Free / Local / MIT", "Marshmallow, attrs"],
        ["SQLAlchemy (2.1.9) + SQLite", "ORM and embedded file database storing sessions, turns, and reports.", "Maps Python classes to SQL tables in local .db file.", "Free / Local / MIT &amp; Public Domain", "PostgreSQL, DuckDB"],
        ["Ollama + qwen2.5:3b", "Local LLM server &amp; quantized model driving parsing, interviewing &amp; scoring.", "Runs GGUF weights via llama.cpp over localhost HTTP.", "Free / Local / MIT &amp; Apache-2.0", "llama-cpp-python, LM Studio"],
        ["PyMuPDF (1.27.2.3)", "High-speed PDF parser &amp; rasterizer in resume_extractor.py.", "C-backed MuPDF extracts text blocks and renders PNGs.", "Free / Local / AGPL-3.0*", "pdfplumber, pypdf"],
        ["python-docx (1.2.0)", "Microsoft Word .docx parser extracting paragraphs &amp; table cells.", "Reads XML parts inside OpenXML ZIP archives.", "Free / Local / MIT", "docx2txt, pandoc"],
        ["pytesseract + Pillow", "Python OCR wrapper &amp; image library for scanned PDF fallback.", "Passes rendered page PNGs to local Tesseract engine.", "Free / Local / Apache-2.0 &amp; HPND", "EasyOCR, PaddleOCR"],
        ["RapidFuzz (3.14.6)", "Fast string similarity matching in compatibility_engine.py.", "C++ fuzzy token-set ratio for skill alias matching.", "Free / Local / MIT", "thefuzz, difflib"],
        ["scikit-learn (1.6.1)", "TF-IDF vectorizer &amp; cosine similarity for resume-JD alignment.", "Sparse term-frequency weighting &amp; vector dot product.", "Free / Local / BSD-3-Clause", "Sentence-Transformers"],
        ["ReportLab (5.0.1)", "PDF generation engine creating downloadable reports &amp; this guide.", "Platypus flowable layout engine writing PDF streams.", "Free / Local / BSD", "WeasyPrint, fpdf2"],
        ["Pytest (9.2.0) &amp; Vitest", "Automated backend &amp; frontend test runners in tests/ and App.test.jsx.", "Fixture-injected unit &amp; integration assertions.", "Free / Local / MIT", "unittest, Jest"],
    ], [30, 44, 40, 32, 30], st))
    story.append(_p("<i>*Note on PyMuPDF: PyMuPDF is AGPL-3.0 for open-source projects; pypdf (BSD-3) is a permissive drop-in alternative if commercial proprietary distribution is needed.</i>", st["cell"]))

    story.append(_p("33. Free Core vs. Optional Dependencies", st["h1"]))
    story.append(_p(
        "• <b>Mandatory Free Stack:</b> Python, FastAPI, SQLite, PyMuPDF, python-docx, RapidFuzz, scikit-learn, ReportLab, React, Vite, Tailwind, Ollama.<br/>"
        "• <b>Optional Free Extensions:</b> Tesseract OCR (only needed if uploading scanned image PDFs) and <code>faster-whisper</code> (only needed for offline Whisper STT beyond the built-in browser Web Speech API).",
        st["body"],
    ))

    story.append(_p("34. Model Download &amp; Setup Instructions", st["h1"]))
    story.append(_p(
        "After installing Ollama on Windows 11, open PowerShell and execute:<br/>"
        "<code>ollama pull qwen2.5:3b</code>  (Default ~1.9 GB, ideal for 8 GB RAM)<br/>"
        "<code>ollama list</code>  (Verify installation)<br/>"
        "<code>ollama serve</code>  (Ensure local API is listening on http://127.0.0.1:11434)",
        st["code"],
    ))

    story.append(_p("35. Future Improvements", st["h1"]))
    for imp in [
        "Piper Neural TTS sidecar executable for ultra-natural offline voice synthesis independent of browser voices.",
        "Live coding sandbox (Monaco Editor + isolated Python/JS runner) for algorithmic DSA technical rounds.",
        "Multi-document portfolio ingestion (GitHub README summaries + cover letters).",
        "Cross-session longitudinal progress charts tracking improvement across multiple mock interviews.",
    ]:
        story.append(_p(f"• {imp}", st["bullet"]))

    # 36. VIVA & TECHNICAL INTERVIEW Q&A
    story.append(_p("36. Technical Interview &amp; Viva Questions with Answers", st["h1"]))
    viva = [
        ("Q1. Why did you use FastAPI instead of Flask or Django?",
         "FastAPI provides native async/await support (critical when waiting on local LLM HTTP calls), automatic Pydantic schema validation, and interactive OpenAPI docs out of the box with minimal boilerplate."),
        ("Q2. How do you ensure the local LLM does not crash the app with malformed JSON?",
         "In llm_client.py, we enable Ollama's format='json', strip accidental markdown fences via extract_json_object(), validate with Pydantic, and automatically retry up to 2 times by feeding the validation error back to the model."),
        ("Q3. How does the interviewer stay human-like instead of asking static questions?",
         "interviewer_engine.py passes the candidate's latest answer, a token-bounded history window, and active follow-up depth to a dedicated system prompt instructing it to probe vague answers, challenge errors politely, and ask only one question per turn."),
        ("Q4. How do you prevent the LLM from overflowing its context window on 20-question interviews?",
         "conversation_manager.py uses a hybrid sliding window: older turns beyond the last 6 are compressed into one-line topic summaries alongside tracked claims and gaps, keeping prompt tokens comfortably under 4096."),
        ("Q5. Why combine deterministic Python logic with the LLM for compatibility analysis?",
         "LLMs can hallucinate skill counts or math scores. Using RapidFuzz and scikit-learn TF-IDF guarantees reproducible skill overlap percentages, while the LLM focuses on semantic gap synthesis and interviewer briefing."),
        ("Q6. How do you handle scanned image-only PDF resumes?",
         "resume_extractor.py checks extracted text density via _is_text_readable(). If insufficient readable text is found, PyMuPDF renders pages to 220-DPI images and invokes pytesseract (Tesseract OCR), returning a clear diagnostic if Tesseract is not installed."),
        ("Q7. How do you protect candidate privacy and prevent security vulnerabilities?",
         "Zero external APIs are used. Uploads undergo extension, 10 MB size, magic-byte, and filename-sanitization checks; PII is redacted before logging; internal evaluation reasoning is hidden during interviews; and DELETE /api/sessions/{id} deletes both DB records and disk files."),
        ("Q8. How are the final /100 scores calculated?",
         "Each turn is evaluated semantically across 6 dimensions (0-10). compute_dimension_scores() deterministically computes weighted averages scaled to 100 across Overall, Technical, Communication, Problem Solving, Resume-Project, JD Relevance, and HR/Behavioural."),
        ("Q9. How can you test the entire backend reliably if Ollama isn't running during automated tests?",
         "Our LLM layer inherits from an abstract BaseLLMClient. In Pytest (conftest.py), FastAPI dependency_overrides swaps OllamaLLMClient for a deterministic MockLLMClient, while dedicated tests also verify OllamaLLMClient's offline error handling."),
        ("Q10. Why choose qwen2.5:3b as the default model?",
         "At ~1.9 GB (4-bit quantized), it runs smoothly on standard 8 GB RAM Windows 11 laptops while providing much stronger structured JSON compliance than older 3B models."),
    ]
    for q, a in viva:
        story.append(_p(f"<b>{q}</b>", st["body"]))
        story.append(_p(a, st["bullet"]))

    doc.build(story)
    print(f"Generated Technical Guide PDF: {OUT_PDF}")


if __name__ == "__main__":
    build_pdf_guide()
