"""Routes for configuring, starting, running, and ending live AI interviews."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AnswerEvaluation, InterviewSession, InterviewTurn
from app.schemas import (
    CompatibilityAnalysis,
    InterviewConfigRequest,
    InterviewStateResponse,
    ParsedJobDescription,
    ParsedResume,
    PublicTurnView,
    SubmitAnswerRequest,
)
from app.services.compatibility_engine import analyze_compatibility
from app.services.conversation_manager import init_memory_state
from app.services.evaluation_engine import evaluate_single_answer
from app.services.interviewer_engine import generate_next_turn, generate_opening_turn
from app.services.llm_client import (
    BaseLLMClient,
    LLMError,
    ModelNotDownloadedError,
    OllamaUnavailableError,
    get_llm_client,
)
from app.services.question_generator import build_question_blueprint

router = APIRouter(prefix="/api/sessions", tags=["Live Interview"])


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
            detail={"code": "SESSION_NOT_FOUND", "message": f"Session '{session_id}' not found."},
        )
    return session


def _elapsed_seconds(session: InterviewSession) -> int:
    if not session.started_at:
        return 0
    start = session.started_at
    end = session.ended_at or datetime.now(timezone.utc)
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    return max(0, int((end - start).total_seconds()))


def _build_state_response(session: InterviewSession) -> InterviewStateResponse:
    turns_public = [
        PublicTurnView(
            turn_index=t.turn_index,
            question_number=t.question_number,
            interviewer_message=t.interviewer_message,
            question_type=t.question_type,
            difficulty=t.difficulty,
            is_follow_up=t.is_follow_up,
            topic=t.topic,
            next_action=t.next_action,
            candidate_answer=t.candidate_answer,
            answer_mode=t.answer_mode,
            created_at=t.created_at,
            answered_at=t.answered_at,
        )
        for t in session.turns
    ]
    answered_count = sum(1 for t in session.turns if t.candidate_answer is not None)
    active_q = min(session.total_questions, max(1, answered_count + (0 if session.status == "completed" else 1)))
    if not session.turns:
        active_q = 0

    return InterviewStateResponse(
        session_id=session.id,
        status=session.status,
        candidate_name=session.candidate_name,
        target_job_title=session.target_job_title,
        config=InterviewConfigRequest(
            interview_type=session.interview_type,
            difficulty=session.difficulty,
            total_questions=session.total_questions,
            duration_minutes=session.duration_minutes,
            interview_style=session.interview_style,
            model_name=session.model_used,
        ),
        current_question_number=active_q,
        total_questions=session.total_questions,
        elapsed_seconds=_elapsed_seconds(session),
        turns=turns_public,
        is_completed=session.status == "completed",
    )


@router.post("/{session_id}/configure", response_model=InterviewConfigRequest)
def configure_interview(
    session_id: str,
    config: InterviewConfigRequest,
    db: Session = Depends(get_db),
):
    """Step 5: Save interview type, difficulty, question limit, duration, and style."""
    session = _get_session_or_404(db, session_id)
    if session.status in {"in_progress", "completed"} and session.turns:
        raise HTTPException(
            status_code=400,
            detail={"code": "INTERVIEW_ALREADY_STARTED", "message": "Cannot reconfigure an active or completed interview."},
        )
    session.interview_type = config.interview_type
    session.difficulty = config.difficulty
    session.total_questions = config.total_questions
    session.duration_minutes = config.duration_minutes
    session.interview_style = config.interview_style
    session.model_used = config.model_name
    db.commit()
    return config


@router.post("/{session_id}/start", response_model=InterviewStateResponse)
async def start_interview(
    session_id: str,
    local_greeting: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    llm_client: BaseLLMClient = Depends(get_llm_client),
):
    """Initialize conversation memory and generate the human-like opening greeting + Question 1."""
    session = _get_session_or_404(db, session_id)
    if not session.resume or not session.resume.parsed_data_json:
        raise HTTPException(
            status_code=400,
            detail={"code": "RESUME_MISSING", "message": "Upload and analyze a resume before starting."},
        )
    if not session.job_description or not session.job_description.parsed_data_json:
        raise HTTPException(
            status_code=400,
            detail={"code": "JD_MISSING", "message": "Provide a job description before starting."},
        )

    if session.turns:
        return _build_state_response(session)

    resume_obj = ParsedResume.model_validate(session.resume.parsed_data_json)
    jd_obj = ParsedJobDescription.model_validate(session.job_description.parsed_data_json)

    if not session.compatibility_json:
        try:
            compat_obj = await analyze_compatibility(
                resume=resume_obj,
                jd=jd_obj,
                resume_raw_text=session.resume.extracted_text,
                llm_client=llm_client,
                model_name=session.model_used,
            )
            session.compatibility_json = compat_obj.model_dump()
        except LLMError as exc:
            _raise_llm_http(exc)
    else:
        compat_obj = CompatibilityAnalysis.model_validate(session.compatibility_json)

    blueprint = build_question_blueprint(
        resume=resume_obj,
        jd=jd_obj,
        compatibility=compat_obj,
        interview_type=session.interview_type,
        total_questions=session.total_questions,
    )
    memory = init_memory_state(
        initial_difficulty=session.difficulty,
        blueprint=blueprint,
        private_brief=compat_obj.private_interviewer_brief,
    )

    try:
        opening = await generate_opening_turn(
            resume=resume_obj,
            jd=jd_obj,
            compatibility=compat_obj,
            memory=memory,
            interview_type=session.interview_type,
            interview_style=session.interview_style,
            total_questions=session.total_questions,
            duration_minutes=session.duration_minutes,
            llm_client=llm_client,
            model_name=session.model_used,
            local_greeting=local_greeting,
        )
    except LLMError as exc:
        _raise_llm_http(exc)

    memory["active_thread"] = {
        "topic": opening.topic,
        "followup_count": 0,
        "max_followups": 2,
    }
    memory["covered_topics"] = [opening.topic]
    memory["blueprint_cursor"] = 1

    turn = InterviewTurn(
        session_id=session.id,
        turn_index=0,
        question_number=1,
        interviewer_message=opening.interviewer_message,
        question_type=opening.question_type,
        difficulty=opening.difficulty,
        is_follow_up=False,
        topic=opening.topic,
        next_action=opening.next_action,
        internal_evaluation_json=opening.evaluation_internal,
    )
    db.add(turn)
    session.memory_state_json = memory
    session.status = "in_progress"
    session.started_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(session)
    return _build_state_response(session)


@router.post("/{session_id}/answer", response_model=InterviewStateResponse)
async def submit_answer(
    session_id: str,
    payload: SubmitAnswerRequest,
    db: Session = Depends(get_db),
    llm_client: BaseLLMClient = Depends(get_llm_client),
):
    """Record candidate answer, evaluate internally, and generate next contextual AI turn."""
    session = _get_session_or_404(db, session_id)
    if session.status != "in_progress":
        raise HTTPException(
            status_code=400,
            detail={"code": "INTERVIEW_NOT_ACTIVE", "message": "Interview is not currently in progress."},
        )

    pending_turn = next((t for t in reversed(session.turns) if t.candidate_answer is None), None)
    if not pending_turn or pending_turn.next_action == "end_interview":
        raise HTTPException(
            status_code=400,
            detail={"code": "NO_PENDING_QUESTION", "message": "There is no pending question awaiting an answer."},
        )

    cleaned_answer = payload.answer.strip()
    if not cleaned_answer:
        raise HTTPException(
            status_code=400,
            detail={"code": "EMPTY_ANSWER", "message": "Please enter or record an answer before submitting."},
        )

    resume_obj = ParsedResume.model_validate(session.resume.parsed_data_json)
    jd_obj = ParsedJobDescription.model_validate(session.job_description.parsed_data_json)
    compat_obj = CompatibilityAnalysis.model_validate(session.compatibility_json)

    pending_turn.candidate_answer = cleaned_answer
    pending_turn.answer_mode = payload.answer_mode
    pending_turn.answered_at = datetime.now(timezone.utc)
    db.flush()

    # Evaluate answer silently in backend (stored for final report, hidden during live interview)
    try:
        eval_out = await evaluate_single_answer(
            turn=pending_turn,
            resume=resume_obj,
            jd=jd_obj,
            llm_client=llm_client,
            model_name=session.model_used,
        )
    except LLMError as exc:
        db.rollback()
        _raise_llm_http(exc)

    eval_record = AnswerEvaluation(
        turn_id=pending_turn.id,
        score=eval_out.score,
        technical_correctness=eval_out.technical_correctness,
        relevance=eval_out.relevance,
        clarity=eval_out.clarity,
        depth=eval_out.depth,
        practical_knowledge=eval_out.practical_knowledge,
        communication=eval_out.communication,
        strengths_json=eval_out.strengths,
        missing_points_json=eval_out.missing_points,
        improvements_json=eval_out.improvements,
        stronger_answer_example=eval_out.stronger_answer_example,
        concise_feedback=eval_out.concise_feedback,
    )
    db.add(eval_record)
    db.flush()

    # Check question limit or duration limit
    time_exceeded = _elapsed_seconds(session) >= (session.duration_minutes * 60)
    memory = dict(session.memory_state_json or {})

    try:
        next_turn_llm = await generate_next_turn(
            resume=resume_obj,
            jd=jd_obj,
            compatibility=compat_obj,
            turns=list(session.turns),
            memory=memory,
            interview_type=session.interview_type,
            interview_style=session.interview_style,
            total_questions=session.total_questions,
            llm_client=llm_client,
            model_name=session.model_used,
            force_end=time_exceeded,
        )
    except LLMError as exc:
        db.rollback()
        _raise_llm_http(exc)

    is_ending = next_turn_llm.next_action == "end_interview"
    new_turn = InterviewTurn(
        session_id=session.id,
        turn_index=len(session.turns),
        question_number=pending_turn.question_number if is_ending else pending_turn.question_number + 1,
        interviewer_message=next_turn_llm.interviewer_message,
        question_type=next_turn_llm.question_type,
        difficulty=next_turn_llm.difficulty,
        is_follow_up=next_turn_llm.is_follow_up,
        topic=next_turn_llm.topic,
        next_action=next_turn_llm.next_action,
        internal_evaluation_json=next_turn_llm.evaluation_internal,
    )
    db.add(new_turn)
    session.memory_state_json = memory

    if is_ending:
        session.status = "completed"
        session.ended_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(session)
    return _build_state_response(session)


@router.post("/{session_id}/end", response_model=InterviewStateResponse)
def end_interview_early(session_id: str, db: Session = Depends(get_db)):
    """Allow candidate to gracefully end the interview early and proceed to evaluation."""
    session = _get_session_or_404(db, session_id)
    if session.status == "completed":
        return _build_state_response(session)

    session.status = "completed"
    session.ended_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(session)
    return _build_state_response(session)


@router.get("/{session_id}/state", response_model=InterviewStateResponse)
def get_interview_state(session_id: str, db: Session = Depends(get_db)):
    """Fetch current interview conversation state."""
    session = _get_session_or_404(db, session_id)
    return _build_state_response(session)
