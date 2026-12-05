"""Routes for generating, fetching, and downloading final PDF evaluation reports."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import InterviewReport, InterviewSession
from app.schemas import (
    CompatibilityAnalysis,
    FinalReportResponse,
    ParsedJobDescription,
    ParsedResume,
)
from app.services.evaluation_engine import build_final_report
from app.services.llm_client import (
    BaseLLMClient,
    LLMError,
    ModelNotDownloadedError,
    OllamaUnavailableError,
    get_llm_client,
)
from app.services.report_generator import generate_interview_report_pdf

router = APIRouter(prefix="/api/sessions", tags=["Evaluation Reports"])


def _get_session_or_404(db: Session, session_id: str) -> InterviewSession:
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=404,
            detail={"code": "SESSION_NOT_FOUND", "message": f"Session '{session_id}' not found."},
        )
    return session


@router.post("/{session_id}/report", response_model=FinalReportResponse)
async def generate_or_get_report(
    session_id: str,
    regenerate: bool = False,
    db: Session = Depends(get_db),
    llm_client: BaseLLMClient = Depends(get_llm_client),
):
    """Generate comprehensive final interview evaluation report and downloadable PDF."""
    session = _get_session_or_404(db, session_id)
    answered = [t for t in session.turns if t.candidate_answer is not None and t.evaluation is not None]
    if not answered:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "NO_ANSWERED_QUESTIONS",
                "message": "At least one answered interview question is required to generate a report.",
            },
        )

    if session.report and not regenerate:
        return FinalReportResponse.model_validate(session.report.report_data_json)

    resume_obj = ParsedResume.model_validate(session.resume.parsed_data_json)
    jd_obj = ParsedJobDescription.model_validate(session.job_description.parsed_data_json)
    compat_obj = CompatibilityAnalysis.model_validate(session.compatibility_json)

    try:
        report_data = await build_final_report(
            session=session,
            resume=resume_obj,
            jd=jd_obj,
            compatibility=compat_obj,
            llm_client=llm_client,
            model_name=session.model_used,
        )
    except LLMError as exc:
        status = 503 if isinstance(exc, (OllamaUnavailableError, ModelNotDownloadedError)) else 502
        raise HTTPException(
            status_code=status,
            detail={"code": exc.code, "message": exc.message, "recovery_steps": exc.recovery_steps},
        ) from exc

    pdf_path = generate_interview_report_pdf(report_data)

    if session.report:
        db.delete(session.report)
        db.flush()

    report_record = InterviewReport(
        session_id=session.id,
        overall_score=report_data.overall_score,
        technical_knowledge_score=report_data.technical_knowledge_score,
        communication_score=report_data.communication_score,
        problem_solving_score=report_data.problem_solving_score,
        resume_project_score=report_data.resume_project_score,
        jd_relevance_score=report_data.jd_relevance_score,
        hr_behavioural_score=report_data.hr_behavioural_score,
        report_data_json=report_data.model_dump(),
        pdf_filepath=pdf_path,
    )
    db.add(report_record)
    session.status = "completed"
    db.commit()
    return report_data


@router.get("/{session_id}/report", response_model=FinalReportResponse)
def get_existing_report(session_id: str, db: Session = Depends(get_db)):
    """Fetch an already-generated evaluation report."""
    session = _get_session_or_404(db, session_id)
    if not session.report:
        raise HTTPException(
            status_code=404,
            detail={"code": "REPORT_NOT_GENERATED", "message": "Report has not been generated yet."},
        )
    return FinalReportResponse.model_validate(session.report.report_data_json)


@router.get("/{session_id}/report/pdf")
def download_report_pdf(session_id: str, db: Session = Depends(get_db)):
    """Download the generated PDF evaluation report."""
    session = _get_session_or_404(db, session_id)
    if not session.report:
        raise HTTPException(
            status_code=404,
            detail={"code": "REPORT_NOT_GENERATED", "message": "Generate the evaluation report first."},
        )

    pdf_path = Path(session.report.pdf_filepath or "")
    if not pdf_path.exists():
        # Re-generate deterministically from stored JSON if PDF was removed
        report_obj = FinalReportResponse.model_validate(session.report.report_data_json)
        pdf_path = Path(generate_interview_report_pdf(report_obj))
        session.report.pdf_filepath = str(pdf_path)
        db.commit()

    safe_candidate = (session.candidate_name or "Candidate").replace(" ", "_")
    filename = f"INTERVIEWMATE_AI_Report_{safe_candidate}_{session_id[:8]}.pdf"
    return FileResponse(path=str(pdf_path), media_type="application/pdf", filename=filename)
