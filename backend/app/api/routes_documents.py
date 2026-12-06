"""Routes for session creation, resume upload/analysis, JD submission, and compatibility."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import InterviewSession, JobDescriptionRecord, ResumeRecord
from app.services.compatibility_engine import analyze_compatibility
from app.services.jd_parser import JobDescriptionError, parse_job_description
from app.services.llm_client import (
    BaseLLMClient,
    LLMError,
    ModelNotDownloadedError,
    OllamaUnavailableError,
    get_llm_client,
)
from app.services.resume_extractor import (
    DocumentExtractionError,
    IMAGE_EXTENSIONS,
    extract_image_text,
    save_and_extract_document,
    store_validated_file,
    validate_upload,
)
from app.services.resume_parser import parse_resume_text

router = APIRouter(prefix="/api/sessions", tags=["Documents & Analysis"])


def _raise_llm_http(exc: LLMError) -> None:
    status = 503 if isinstance(exc, (OllamaUnavailableError, ModelNotDownloadedError)) else 502
    raise HTTPException(
        status_code=status,
        detail={
            "code": exc.code,
            "message": exc.message,
            "recovery_steps": exc.recovery_steps,
        },
    )


def _get_session_or_404(db: Session, session_id: str) -> InterviewSession:
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=404,
            detail={"code": "SESSION_NOT_FOUND", "message": f"Interview session '{session_id}' not found."},
        )
    return session


@router.post("")
def create_session(db: Session = Depends(get_db)):
    """Create a new local interview session."""
    session_id = str(uuid.uuid4())
    session = InterviewSession(id=session_id, status="created")
    db.add(session)
    db.commit()
    return {"session_id": session_id, "status": session.status}


@router.post("/{session_id}/resume")
async def upload_and_analyze_resume(
    session_id: str,
    file: UploadFile = File(...),
    model_name: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
    llm_client: BaseLLMClient = Depends(get_llm_client),
):
    """Step 1 & 3: Validate, extract (PDF/DOCX + OCR fallback), and parse resume."""
    session = _get_session_or_404(db, session_id)
    content = await file.read()

    try:
        extracted = save_and_extract_document(file.filename or "resume.pdf", content, session_id)
    except DocumentExtractionError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": exc.code, "message": exc.message, "recovery_steps": exc.recovery_steps},
        ) from exc

    try:
        parsed = await parse_resume_text(extracted.text, llm_client=llm_client, model_name=model_name)
    except LLMError as exc:
        # Remove uploaded file if parsing could not proceed due to AI error? Keep or clean safely.
        _raise_llm_http(exc)

    # Replace existing resume record if re-uploaded in the same session
    if session.resume:
        old_path = Path(session.resume.stored_filepath)
        if old_path.exists():
            old_path.unlink(missing_ok=True)
        db.delete(session.resume)
        db.flush()

    record = ResumeRecord(
        session_id=session.id,
        original_filename=extracted.original_filename,
        stored_filepath=extracted.stored_filepath,
        file_type=extracted.file_type,
        file_size_bytes=extracted.file_size_bytes,
        page_count=extracted.page_count,
        extraction_method=extracted.extraction_method,
        used_ocr=extracted.used_ocr,
        extracted_text=extracted.text,
        parsed_data_json=parsed.model_dump(),
    )
    db.add(record)
    session.candidate_name = parsed.candidate_name
    session.status = "documents_uploaded" if session.job_description else "resume_uploaded"
    db.commit()

    return {
        "session_id": session.id,
        "metadata": {
            "filename": extracted.original_filename,
            "file_type": extracted.file_type,
            "file_size_bytes": extracted.file_size_bytes,
            "page_count": extracted.page_count,
            "extraction_method": extracted.extraction_method,
            "used_ocr": extracted.used_ocr,
            "extracted_char_count": len(extracted.text),
        },
        "parsed_resume": parsed.model_dump(),
    }


@router.post("/{session_id}/jd")
async def upload_and_analyze_jd(
    session_id: str,
    jd_text: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
    model_name: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
    llm_client: BaseLLMClient = Depends(get_llm_client),
):
    """Step 2: Accept pasted JD text or PDF/DOCX JD file and extract structured requirements."""
    session = _get_session_or_404(db, session_id)

    source_type = "text"
    original_filename = None
    stored_filepath = None

    if file is not None and file.filename:
        content = await file.read()
        try:
            safe_name, file_type = validate_upload(file.filename, content, allow_images=True)
        except DocumentExtractionError as exc:
            raise HTTPException(
                status_code=400,
                detail={"code": exc.code, "message": exc.message, "recovery_steps": exc.recovery_steps},
            ) from exc

        if f".{file_type}" in IMAGE_EXTENSIONS:
            stored_filepath = store_validated_file(safe_name, content, f"{session_id}_jd")
            source_type = f"image/{file_type}"
            original_filename = safe_name
            raw_jd = ""
            try:
                raw_jd = extract_image_text(content)
            except DocumentExtractionError:
                raw_jd = ""

            if len(raw_jd.strip()) < 5:
                mime = f"image/{'jpeg' if file_type == 'jpg' else file_type}"
                raw_jd = await llm_client.extract_text_from_image(content, mime_type=mime)

            if len(raw_jd.strip()) < 5:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "code": "IMAGE_TEXT_EXTRACTION_FAILED",
                        "message": "Could not read job description text from the uploaded image.",
                        "recovery_steps": [
                            "Upload a clearer screenshot, paste the JD text/title, or install Tesseract OCR locally."
                        ],
                    },
                )
        else:
            try:
                extracted = save_and_extract_document(file.filename, content, f"{session_id}_jd")
            except DocumentExtractionError as exc:
                raise HTTPException(
                    status_code=400,
                    detail={"code": exc.code, "message": exc.message, "recovery_steps": exc.recovery_steps},
                ) from exc
            raw_jd = extracted.text
            source_type = extracted.file_type
            original_filename = extracted.original_filename
            stored_filepath = extracted.stored_filepath
    else:
        raw_jd = jd_text or ""

    try:
        parsed_jd = await parse_job_description(raw_jd, llm_client=llm_client, model_name=model_name)
    except JobDescriptionError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": exc.code, "message": exc.message, "recovery_steps": exc.recovery_steps},
        ) from exc
    except LLMError as exc:
        _raise_llm_http(exc)

    if session.job_description:
        if session.job_description.stored_filepath:
            Path(session.job_description.stored_filepath).unlink(missing_ok=True)
        db.delete(session.job_description)
        db.flush()

    jd_record = JobDescriptionRecord(
        session_id=session.id,
        source_type=source_type,
        original_filename=original_filename,
        stored_filepath=stored_filepath,
        raw_text=raw_jd,
        parsed_data_json=parsed_jd.model_dump(),
    )
    db.add(jd_record)
    session.target_job_title = parsed_jd.job_title
    session.status = "documents_uploaded" if session.resume else "jd_uploaded"
    db.commit()

    return {
        "session_id": session.id,
        "source_type": source_type,
        "original_filename": original_filename,
        "parsed_jd": parsed_jd.model_dump(),
    }


@router.post("/{session_id}/analyze-compatibility")
async def run_compatibility_analysis(
    session_id: str,
    model_name: Optional[str] = None,
    db: Session = Depends(get_db),
    llm_client: BaseLLMClient = Depends(get_llm_client),
):
    """Step 4: Compare parsed Resume against Job Description and prepare interviewer briefing."""
    session = _get_session_or_404(db, session_id)
    if not session.resume or not session.resume.parsed_data_json:
        raise HTTPException(
            status_code=400,
            detail={"code": "RESUME_MISSING", "message": "Please upload and analyze a resume first."},
        )
    if not session.job_description or not session.job_description.parsed_data_json:
        raise HTTPException(
            status_code=400,
            detail={"code": "JD_MISSING", "message": "Please provide a job description first."},
        )

    from app.schemas import ParsedJobDescription, ParsedResume

    resume_obj = ParsedResume.model_validate(session.resume.parsed_data_json)
    jd_obj = ParsedJobDescription.model_validate(session.job_description.parsed_data_json)

    try:
        compat = await analyze_compatibility(
            resume=resume_obj,
            jd=jd_obj,
            resume_raw_text=session.resume.extracted_text,
            llm_client=llm_client,
            model_name=model_name,
        )
    except LLMError as exc:
        _raise_llm_http(exc)

    session.compatibility_json = compat.model_dump()
    session.status = "ready"
    db.commit()

    # Return public overview (exclude private_interviewer_brief from candidate-facing response)
    public_view = compat.model_dump()
    public_view.pop("private_interviewer_brief", None)
    return {"session_id": session.id, "compatibility": public_view}
