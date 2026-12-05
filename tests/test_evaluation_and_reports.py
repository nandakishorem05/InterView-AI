"""Tests for answer evaluation scoring and ReportLab PDF report generation."""

from pathlib import Path
import fitz

from app.models import AnswerEvaluation, InterviewTurn
from app.schemas import FinalReportResponse, LearningResource, QuestionReportItem
from app.services.evaluation_engine import compute_dimension_scores
from app.services.report_generator import generate_interview_report_pdf


def test_compute_dimension_scores_calculates_all_subscores():
    t1 = InterviewTurn(
        session_id="s1",
        turn_index=0,
        question_number=1,
        interviewer_message="Tell me about your Flight Price Prediction project.",
        question_type="Resume-Project",
        topic="Flight Price Prediction",
        candidate_answer="I built an ML pipeline using Random Forest.",
    )
    t1.evaluation = AnswerEvaluation(
        turn_id=1,
        score=8.0,
        technical_correctness=8.0,
        relevance=9.0,
        clarity=8.0,
        depth=7.0,
        practical_knowledge=8.0,
        communication=8.0,
    )

    t2 = InterviewTurn(
        session_id="s1",
        turn_index=1,
        question_number=2,
        interviewer_message="Describe a time you resolved a team disagreement.",
        question_type="Behavioural-STAR",
        topic="Teamwork",
        candidate_answer="Situation, Task, Action, Result...",
    )
    t2.evaluation = AnswerEvaluation(
        turn_id=2,
        score=9.0,
        technical_correctness=8.0,
        relevance=9.0,
        clarity=9.0,
        depth=8.0,
        practical_knowledge=8.0,
        communication=9.0,
    )

    scores = compute_dimension_scores([t1, t2])
    assert scores["overall_score"] == 85.0
    assert scores["resume_project_score"] == 80.0
    assert scores["hr_behavioural_score"] == 90.0
    assert scores["jd_relevance_score"] == 90.0


def test_generate_interview_report_pdf_creates_valid_pdf(isolated_env):
    report = FinalReportResponse(
        session_id="test-pdf-session",
        candidate_name="Aarav Sharma",
        target_job_title="Junior Data Scientist",
        interview_date="2026-11-30 12:00 UTC",
        interview_duration="8m 15s",
        total_questions=5,
        questions_answered=2,
        overall_score=84.0,
        technical_knowledge_score=82.0,
        communication_score=86.0,
        problem_solving_score=80.0,
        resume_project_score=85.0,
        jd_relevance_score=88.0,
        hr_behavioural_score=84.0,
        question_evaluations=[
            QuestionReportItem(
                question_number=1,
                question="Tell me about Flight Price Prediction.",
                question_type="Resume-Project",
                topic="Flight Price Prediction",
                difficulty="Intermediate",
                is_follow_up=False,
                candidate_answer="I predicted airline prices with Random Forest.",
                score=8.0,
                strengths=["Clear goal"],
                missing_points=["Metrics like RMSE/R2"],
                improvements=["Quantify validation results"],
                suggested_improved_answer="I trained a Random Forest Regressor and achieved R2=0.84.",
            )
        ],
        weak_technical_areas=["FastAPI deployment"],
        topics_to_study=["RMSE vs MAE"],
        recommended_learning_resources=[
            LearningResource(
                topic="Scikit-learn Metrics",
                why_important="Core regression evaluation",
                recommended_resource="https://scikit-learn.org/stable/modules/model_evaluation.html",
            )
        ],
        final_interviewer_feedback="Strong ML fundamentals.",
        hiring_readiness_assessment="Strong Practice Readiness",
        pdf_available=True,
    )

    pdf_path = Path(generate_interview_report_pdf(report))
    assert pdf_path.exists()
    raw = pdf_path.read_bytes()
    assert raw.startswith(b"%PDF")

    doc = fitz.open(str(pdf_path))
    full_text = "\n".join(page.get_text("text") for page in doc)
    doc.close()

    normalized_text = " ".join(full_text.lower().split())
    assert "interviewmate ai" in normalized_text
    assert "aarav sharma" in normalized_text
    assert "junior data scientist" in normalized_text
    assert "84.0" in normalized_text
    assert "practice purposes only" in normalized_text
