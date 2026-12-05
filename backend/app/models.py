"""SQLAlchemy ORM models for INTERVIEWMATE AI local persistence."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InterviewSession(Base):
    """Represents a full interview workflow session from upload to final report."""

    __tablename__ = "interview_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    status: Mapped[str] = mapped_column(String(32), default="created", index=True)
    candidate_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    target_job_title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # Interview configuration
    interview_type: Mapped[str] = mapped_column(String(32), default="Mixed")
    difficulty: Mapped[str] = mapped_column(String(32), default="Intermediate")
    total_questions: Mapped[int] = mapped_column(Integer, default=10)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=20)
    interview_style: Mapped[str] = mapped_column(String(32), default="Professional")
    model_used: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    # Compatibility analysis & internal interviewer memory
    compatibility_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    memory_state_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    # Timing
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    resume: Mapped[Optional["ResumeRecord"]] = relationship(
        back_populates="session", uselist=False, cascade="all, delete-orphan"
    )
    job_description: Mapped[Optional["JobDescriptionRecord"]] = relationship(
        back_populates="session", uselist=False, cascade="all, delete-orphan"
    )
    turns: Mapped[List["InterviewTurn"]] = relationship(
        back_populates="session",
        order_by="InterviewTurn.turn_index",
        cascade="all, delete-orphan",
    )
    report: Mapped[Optional["InterviewReport"]] = relationship(
        back_populates="session", uselist=False, cascade="all, delete-orphan"
    )


class ResumeRecord(Base):
    """Stores metadata and structured analysis of an uploaded resume."""

    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("interview_sessions.id", ondelete="CASCADE"), unique=True
    )
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filepath: Mapped[str] = mapped_column(String(500))
    file_type: Mapped[str] = mapped_column(String(20))
    file_size_bytes: Mapped[int] = mapped_column(Integer)
    page_count: Mapped[int] = mapped_column(Integer, default=1)
    extraction_method: Mapped[str] = mapped_column(String(50), default="text")
    used_ocr: Mapped[bool] = mapped_column(Boolean, default=False)
    extracted_text: Mapped[str] = mapped_column(Text)
    parsed_data_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    session: Mapped["InterviewSession"] = relationship(back_populates="resume")


class JobDescriptionRecord(Base):
    """Stores metadata and structured analysis of the target job description."""

    __tablename__ = "job_descriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("interview_sessions.id", ondelete="CASCADE"), unique=True
    )
    source_type: Mapped[str] = mapped_column(String(20), default="text")
    original_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    stored_filepath: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text)
    parsed_data_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    session: Mapped["InterviewSession"] = relationship(back_populates="job_description")


class InterviewTurn(Base):
    """Stores one question-answer turn in an interview conversation."""

    __tablename__ = "interview_turns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True
    )
    turn_index: Mapped[int] = mapped_column(Integer)
    question_number: Mapped[int] = mapped_column(Integer)
    interviewer_message: Mapped[str] = mapped_column(Text)
    question_type: Mapped[str] = mapped_column(String(40), default="Technical")
    difficulty: Mapped[str] = mapped_column(String(32), default="Intermediate")
    is_follow_up: Mapped[bool] = mapped_column(Boolean, default=False)
    topic: Mapped[str] = mapped_column(String(120), default="General")
    next_action: Mapped[str] = mapped_column(String(40), default="ask_question")
    internal_evaluation_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    candidate_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    answer_mode: Mapped[str] = mapped_column(String(20), default="text")
    answered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    session: Mapped["InterviewSession"] = relationship(back_populates="turns")
    evaluation: Mapped[Optional["AnswerEvaluation"]] = relationship(
        back_populates="turn", uselist=False, cascade="all, delete-orphan"
    )


class AnswerEvaluation(Base):
    """Stores detailed evaluation for an answered interview turn."""

    __tablename__ = "answer_evaluations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    turn_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("interview_turns.id", ondelete="CASCADE"), unique=True
    )
    score: Mapped[float] = mapped_column(Float, default=0.0)
    technical_correctness: Mapped[float] = mapped_column(Float, default=0.0)
    relevance: Mapped[float] = mapped_column(Float, default=0.0)
    clarity: Mapped[float] = mapped_column(Float, default=0.0)
    depth: Mapped[float] = mapped_column(Float, default=0.0)
    practical_knowledge: Mapped[float] = mapped_column(Float, default=0.0)
    communication: Mapped[float] = mapped_column(Float, default=0.0)

    strengths_json: Mapped[List[str]] = mapped_column(JSON, default=list)
    missing_points_json: Mapped[List[str]] = mapped_column(JSON, default=list)
    improvements_json: Mapped[List[str]] = mapped_column(JSON, default=list)
    stronger_answer_example: Mapped[str] = mapped_column(Text, default="")
    concise_feedback: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    turn: Mapped["InterviewTurn"] = relationship(back_populates="evaluation")


class InterviewReport(Base):
    """Stores the final comprehensive evaluation report and generated PDF path."""

    __tablename__ = "interview_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("interview_sessions.id", ondelete="CASCADE"), unique=True
    )
    overall_score: Mapped[float] = mapped_column(Float, default=0.0)
    technical_knowledge_score: Mapped[float] = mapped_column(Float, default=0.0)
    communication_score: Mapped[float] = mapped_column(Float, default=0.0)
    problem_solving_score: Mapped[float] = mapped_column(Float, default=0.0)
    resume_project_score: Mapped[float] = mapped_column(Float, default=0.0)
    jd_relevance_score: Mapped[float] = mapped_column(Float, default=0.0)
    hr_behavioural_score: Mapped[float] = mapped_column(Float, default=0.0)

    report_data_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    pdf_filepath: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    session: Mapped["InterviewSession"] = relationship(back_populates="report")
