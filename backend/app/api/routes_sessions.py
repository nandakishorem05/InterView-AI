"""Routes for session listing, detail retrieval, and privacy-safe deletion."""

from __future__ import annotations

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import InterviewSession
from app.schemas import SessionSummaryItem

router = APIRouter(prefix="/api/sessions", tags=["Sessions & Privacy"])


@router.get("", response_model=List[SessionSummaryItem])
def list_sessions(db: Session = Depends(get_db)):
    """List saved local interview sessions ordered newest first."""
    sessions = db.query(InterviewSession).order_by(InterviewSession.created_at.desc()).all()
    items: List[SessionSummaryItem] = []
    for s in sessions:
        answered = sum(1 for t in s.turns if t.candidate_answer is not None)
        items.append(
            SessionSummaryItem(
                session_id=s.id,
                status=s.status,
                candidate_name=s.candidate_name,
                target_job_title=s.target_job_title,
                interview_type=s.interview_type,
                difficulty=s.difficulty,
                total_questions=s.total_questions,
                questions_answered=answered,
                overall_score=s.report.overall_score if s.report else None,
                created_at=s.created_at,
                has_report=s.report is not None,
            )
        )
    return items


@router.get("/{session_id}")
def get_session_detail(session_id: str, db: Session = Depends(get_db)):
    """Retrieve complete session metadata and parsed resume/JD/compatibility (excluding private brief)."""
    s = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not s:
        raise HTTPException(
            status_code=404,
            detail={"code": "SESSION_NOT_FOUND", "message": f"Session '{session_id}' not found."},
        )

    compat = dict(s.compatibility_json) if s.compatibility_json else None
    if compat:
        compat.pop("private_interviewer_brief", None)

    return {
        "session_id": s.id,
        "status": s.status,
        "candidate_name": s.candidate_name,
        "target_job_title": s.target_job_title,
        "config": {
            "interview_type": s.interview_type,
            "difficulty": s.difficulty,
            "total_questions": s.total_questions,
            "duration_minutes": s.duration_minutes,
            "interview_style": s.interview_style,
            "model_name": s.model_used,
        },
        "resume": (
            {
                "filename": s.resume.original_filename,
                "file_type": s.resume.file_type,
                "page_count": s.resume.page_count,
                "extraction_method": s.resume.extraction_method,
                "used_ocr": s.resume.used_ocr,
                "parsed": s.resume.parsed_data_json,
            }
            if s.resume
            else None
        ),
        "job_description": (
            {
                "source_type": s.job_description.source_type,
                "original_filename": s.job_description.original_filename,
                "parsed": s.job_description.parsed_data_json,
            }
            if s.job_description
            else None
        ),
        "compatibility": compat,
        "has_report": s.report is not None,
    }


@router.delete("/{session_id}")
def delete_session(session_id: str, db: Session = Depends(get_db)):
    """Delete an interview session and securely remove all associated local files."""
    s = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not s:
        raise HTTPException(
            status_code=404,
            detail={"code": "SESSION_NOT_FOUND", "message": f"Session '{session_id}' not found."},
        )

    files_to_remove = []
    if s.resume and s.resume.stored_filepath:
        files_to_remove.append(Path(s.resume.stored_filepath))
    if s.job_description and s.job_description.stored_filepath:
        files_to_remove.append(Path(s.job_description.stored_filepath))
    if s.report and s.report.pdf_filepath:
        files_to_remove.append(Path(s.report.pdf_filepath))

    db.delete(s)
    db.commit()

    removed_count = 0
    for fpath in files_to_remove:
        try:
            if fpath.exists():
                fpath.unlink()
                removed_count += 1
        except OSError:
            pass

    return {
        "deleted": True,
        "session_id": session_id,
        "files_removed": removed_count,
    }
