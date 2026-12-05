"""Pytest fixtures providing isolated local SQLite DB, temp dirs, and a deterministic MockLLMClient."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional, Type, TypeVar

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas import (  # noqa: E402
    AnswerEvaluationOutput,
    CompatibilityAnalysis,
    EducationItem,
    InterviewerLLMResponse,
    LearningResource,
    OllamaStatusResponse,
    ParsedJobDescription,
    ParsedResume,
    ProjectDetail,
    WorkExperienceItem,
)
from app.services.llm_client import BaseLLMClient, get_llm_client  # noqa: E402

T = TypeVar("T", bound=BaseModel)


class MockLLMClient(BaseLLMClient):
    """Deterministic local LLM double for fast, repeatable automated verification."""

    def __init__(self):
        self.turn_counter = 0

    async def check_status(self, preferred_model: Optional[str] = None) -> OllamaStatusResponse:
        model = preferred_model or "qwen2.5:3b"
        return OllamaStatusResponse(
            ollama_reachable=True,
            base_url="http://127.0.0.1:11434",
            configured_model=model,
            active_model=model,
            model_available=True,
            installed_models=[model],
            status_code="READY",
            message=f"Mock local AI ready ({model}).",
            recovery_steps=[],
            recommended_models=[],
        )

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_model: Type[T],
        model_name: Optional[str] = None,
        temperature: float = 0.3,
        max_retries: int = 2,
    ) -> T:
        name = schema_model.__name__

        if name == "ParsedResume":
            is_fs = "Priya Nair" in user_prompt or "Kanban" in user_prompt
            if is_fs:
                data = ParsedResume(
                    candidate_name="Priya Nair",
                    education=[
                        EducationItem(
                            degree="Bachelor of Computer Applications (BCA)",
                            institution="Savitribai Phule Pune University",
                            year_or_duration="2021 - 2024",
                        )
                    ],
                    work_experience=[
                        WorkExperienceItem(
                            role="Junior Software Developer",
                            company="CloudCraft Solutions",
                            duration="Jul 2024 - Present",
                            highlights=["Developed REST APIs in FastAPI and PostgreSQL"],
                            is_internship=False,
                        )
                    ],
                    technical_skills=["JavaScript", "React", "FastAPI", "Python", "SQL", "Docker"],
                    projects=[
                        ProjectDetail(
                            name="TaskFlow Kanban Workspace",
                            problem_solved="Team task tracking with role-based permissions",
                            technologies=["React", "Tailwind CSS", "FastAPI", "SQLAlchemy"],
                            contribution="Full-stack development and Pytest integration suite",
                            implementation_details="REST API backend + drag-and-drop React frontend",
                            technical_concepts=["REST", "ORM", "JWT Authentication"],
                            possible_limitations=["Single-node SQLite concurrency under heavy writes"],
                            interviewer_questions=["How did you structure FastAPI routes and SQLAlchemy sessions?"],
                        )
                    ],
                    experience_duration="10 months",
                    summary="Full-stack developer experienced in React and FastAPI.",
                )
            else:
                data = ParsedResume(
                    candidate_name="Aarav Sharma",
                    education=[
                        EducationItem(
                            degree="BCA in Computer Science & Data Analytics",
                            institution="National Institute of Computing",
                            year_or_duration="2022 - 2025",
                            details="CGPA: 8.6 / 10",
                        )
                    ],
                    internships=[
                        WorkExperienceItem(
                            role="Data Science Intern",
                            company="FinMetrics Analytics Pvt. Ltd.",
                            duration="Jan 2025 - May 2025",
                            highlights=["Cleaned 120k+ row churn datasets using Python and Pandas"],
                            is_internship=True,
                        )
                    ],
                    technical_skills=[
                        "Python", "SQL", "Pandas", "NumPy", "Scikit-learn", "Machine Learning", "RAG", "Ollama"
                    ],
                    soft_skills=["Analytical thinking", "Communication", "Teamwork"],
                    projects=[
                        ProjectDetail(
                            name="Flight Price Prediction System",
                            problem_solved="Predicting domestic airline ticket fare ranges before booking",
                            technologies=["Python", "Pandas", "NumPy", "Scikit-learn", "Machine Learning"],
                            contribution="Feature engineering, encoding, model comparison",
                            implementation_details="One-Hot Encoding + Random Forest Regressor (R2 = 0.84)",
                            technical_concepts=["Ensemble Learning", "Categorical Encoding", "Regression Metrics"],
                            possible_limitations=["Static historical pricing data without real-time demand spikes"],
                            interviewer_questions=[
                                "Why did you choose Random Forest over Linear Regression?",
                                "How did you encode airline and destination features?",
                            ],
                        ),
                        ProjectDetail(
                            name="Local Document Q&A Chatbot using RAG",
                            problem_solved="Offline Q&A over study PDFs without paid APIs",
                            technologies=["Python", "LangChain", "RAG", "Sentence Transformers", "ChromaDB", "Ollama"],
                            contribution="Chunking pipeline, vector indexing, prompt integration",
                            implementation_details="500-char overlapping chunks + top-4 similarity retrieval",
                            technical_concepts=["Embeddings", "Vector Similarity", "Hallucination Mitigation"],
                            possible_limitations=["Fixed chunk size may split tables"],
                            interviewer_questions=["How did you decide on 500-character chunk size?"],
                        ),
                    ],
                    certifications=["Google Data Analytics Certificate"],
                    experience_duration="5 months (internship)",
                    summary="Aspiring Junior Data Scientist with hands-on ML and local RAG projects.",
                )
            return schema_model.model_validate(data.model_dump())

        if name == "ParsedJobDescription":
            data = ParsedJobDescription(
                job_title="Junior Data Scientist" if "Data Scientist" in user_prompt else "Junior Full-Stack Developer",
                required_skills=["Python", "Pandas", "NumPy", "Scikit-learn", "Machine Learning", "SQL", "Git"],
                preferred_skills=["RAG", "LLM", "FastAPI", "Docker"],
                experience_requirements="0-2 years",
                responsibilities=["Build and evaluate supervised ML models", "Engineer features"],
                technical_requirements=["Regression & classification fundamentals", "Data cleaning"],
                education_requirements="Bachelor's in CS/BCA/Data Science",
                tools_and_technologies=["Python", "Scikit-learn", "PostgreSQL", "Ollama"],
                role_level="Junior",
                summary="Entry-level Data Scientist building and evaluating ML models.",
            )
            return schema_model.model_validate(data.model_dump())

        if name == "_CompatibilityLLMOutput":
            return schema_model.model_validate(
                {
                    "relevant_projects": ["Flight Price Prediction System", "Local Document Q&A Chatbot using RAG"],
                    "relevant_experience": ["Data Science Intern at FinMetrics Analytics Pvt. Ltd."],
                    "technical_knowledge_required": ["Regression metrics", "Feature encoding", "SQL joins"],
                    "struggle_areas": ["Production API deployment with Docker/FastAPI", "Statistics hypothesis testing"],
                    "private_interviewer_brief": (
                        "Candidate has strong academic/internship exposure to Python, Pandas, and Random Forest "
                        "via Flight Price Prediction, plus local RAG experience. Probe depth on model choice, "
                        "categorical encoding, evaluation metrics, and production deployment gaps (Docker/FastAPI)."
                    ),
                }
            )

        if name == "InterviewerLLMResponse":
            if '"turn_phase": "OPENING"' in user_prompt:
                return schema_model.model_validate(
                    {
                        "interviewer_message": (
                            "Hi Aarav! Welcome to your practice interview for the Junior Data Scientist role. "
                            "We'll go one question at a time with follow-ups just like a real conversation. "
                            "To start off, tell me about your Flight Price Prediction System project—what problem "
                            "were you trying to solve and how did you approach it?"
                        ),
                        "question_type": "Resume-Project",
                        "difficulty": "Intermediate",
                        "is_follow_up": False,
                        "evaluation_internal": {
                            "previous_answer_quality": "none",
                            "noticed_claims": [],
                            "gaps_or_mistakes": [],
                            "reasoning_note": "Opening personalized resume project question.",
                        },
                        "next_action": "ask_question",
                        "topic": "Flight Price Prediction",
                    }
                )
            if '"turn_phase": "CLOSING"' in user_prompt:
                return schema_model.model_validate(
                    {
                        "interviewer_message": (
                            "Thank you for walking me through your work and reasoning today, Aarav. "
                            "That wraps up our practice interview—your detailed evaluation report is ready to view."
                        ),
                        "question_type": "Closing",
                        "difficulty": "Intermediate",
                        "is_follow_up": False,
                        "evaluation_internal": {
                            "previous_answer_quality": "strong",
                            "noticed_claims": [],
                            "gaps_or_mistakes": [],
                            "reasoning_note": "Closing interview cleanly.",
                        },
                        "next_action": "end_interview",
                        "topic": "Closing",
                    }
                )

            self.turn_counter += 1
            if "machine learning" in user_prompt.lower() and self.turn_counter == 1:
                msg = (
                    "Interesting! Which specific machine learning algorithm did you choose for the flight "
                    "price prediction, and why did you select it over Linear Regression?"
                )
                is_fu = True
                action = "follow_up"
                topic = "Flight Price Prediction"
                qtype = "Resume-Project"
            elif self.turn_counter == 2:
                msg = (
                    "Good point on non-linear relationships. How did you handle categorical features such "
                    "as airline and destination before feeding them into the model?"
                )
                is_fu = True
                action = "follow_up"
                topic = "Flight Price Prediction"
                qtype = "JD-Technical"
            else:
                msg = (
                    "Now shifting to your Local Document Q&A RAG project: how did you split documents into "
                    "chunks and mitigate hallucinations?"
                )
                is_fu = False
                action = "ask_question"
                topic = "RAG Architecture"
                qtype = "Technical"

            return schema_model.model_validate(
                {
                    "interviewer_message": msg,
                    "question_type": qtype,
                    "difficulty": "Intermediate",
                    "is_follow_up": is_fu,
                    "evaluation_internal": {
                        "previous_answer_quality": "partial" if is_fu else "strong",
                        "noticed_claims": ["Used Random Forest"],
                        "gaps_or_mistakes": ["Did not yet mention evaluation metric"] if is_fu else [],
                        "reasoning_note": "Testing adaptive follow-up logic.",
                    },
                    "next_action": action,
                    "topic": topic,
                }
            )

        if name == "AnswerEvaluationOutput":
            return schema_model.model_validate(
                AnswerEvaluationOutput(
                    score=8.0,
                    technical_correctness=8.2,
                    relevance=8.5,
                    clarity=7.8,
                    depth=7.5,
                    practical_knowledge=8.0,
                    communication=8.0,
                    strengths=["Clear explanation of project objective", "Relevant technology choice"],
                    missing_points=["Could mention cross-validation and RMSE/MAE metrics"],
                    improvements=["Quantify baseline vs final model error"],
                    stronger_answer_example=(
                        "I framed flight fare prediction as a supervised regression task, compared Linear Regression "
                        "against Random Forest using RMSE and R2 via 5-fold cross-validation, and one-hot encoded "
                        "airline and route features."
                    ),
                    concise_feedback="Solid foundational explanation with room to add concrete evaluation metrics.",
                ).model_dump()
            )

        if name == "_FinalSynthesisLLM":
            return schema_model.model_validate(
                {
                    "weak_technical_areas": ["Production deployment (Docker/FastAPI)", "Cross-validation metrics"],
                    "topics_to_study": ["RMSE vs MAE vs R2 trade-offs", "FastAPI model serving", "Vector chunking"],
                    "recommended_learning_resources": [
                        LearningResource(
                            topic="Model Evaluation Metrics",
                            why_important="Core skill for Data Scientist interviews",
                            recommended_resource="Scikit-learn User Guide: Model Evaluation (scikit-learn.org)",
                        ).model_dump()
                    ],
                    "final_interviewer_feedback": (
                        "Aarav demonstrated strong hands-on familiarity with Python ML workflows and explained "
                        "project decisions clearly. Focusing on quantitative validation metrics and API deployment "
                        "will make future responses interview-ready."
                    ),
                    "hiring_readiness_assessment": (
                        "Strong Practice Readiness — Core ML and project storytelling are solid; reinforce "
                        "evaluation metrics and production deployment basics."
                    ),
                }
            )

        raise ValueError(f"Unhandled mock schema: {name}")


@pytest.fixture()
def isolated_env(tmp_path, monkeypatch):
    """Configure isolated SQLite DB, upload dir, and report dir per test."""
    db_path = tmp_path / "test_interviewmate.db"
    upload_dir = tmp_path / "uploads"
    reports_dir = tmp_path / "reports"
    upload_dir.mkdir()
    reports_dir.mkdir()

    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))
    monkeypatch.setattr(settings, "reports_dir", str(reports_dir))

    test_engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    mock_llm = MockLLMClient()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_llm_client] = lambda: mock_llm

    yield {
        "client": TestClient(app),
        "db_session_factory": TestingSessionLocal,
        "upload_dir": upload_dir,
        "reports_dir": reports_dir,
        "mock_llm": mock_llm,
    }

    app.dependency_overrides.clear()
    test_engine.dispose()
