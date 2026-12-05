"""Tests for conversation memory, adaptive difficulty, and human-like follow-up generation."""

import asyncio

from app.models import InterviewTurn
from app.schemas import CompatibilityAnalysis, ParsedJobDescription, ParsedResume, ProjectDetail
from app.services.conversation_manager import (
    adapt_difficulty,
    build_conversation_context,
    init_memory_state,
    update_memory_after_turn,
)
from app.services.interviewer_engine import generate_next_turn, generate_opening_turn
from app.services.question_generator import build_question_blueprint


def test_memory_difficulty_adaptation_and_context_window():
    blueprint = [{"category": "Resume-Project", "topic": "Flight Price Prediction", "seed_hint": "Ask"}]
    mem = init_memory_state("Intermediate", blueprint, "Private brief")

    assert adapt_difficulty(mem, "strong") == "Intermediate"
    assert adapt_difficulty(mem, "strong") == "Advanced"
    assert adapt_difficulty(mem, "weak") == "Advanced"
    assert adapt_difficulty(mem, "weak") == "Intermediate"

    # Turn 1 opens topic thread
    update_memory_after_turn(
        mem,
        topic="Flight Price Prediction",
        is_follow_up=False,
        eval_internal={"previous_answer_quality": "none", "noticed_claims": [], "gaps_or_mistakes": []},
    )
    # Turn 2 follows up on the same topic thread
    update_memory_after_turn(
        mem,
        topic="Flight Price Prediction",
        is_follow_up=True,
        eval_internal={
            "previous_answer_quality": "partial",
            "noticed_claims": ["Random Forest"],
            "gaps_or_mistakes": ["No evaluation metric mentioned"],
        },
    )
    assert "Random Forest" in mem["candidate_claims"]
    assert mem["active_thread"]["followup_count"] == 1

    # Verify context window handles > 6 turns without crashing and summarizes older turns
    turns = [
        InterviewTurn(
            session_id="s1",
            turn_index=i,
            question_number=i + 1,
            interviewer_message=f"Question {i+1}",
            question_type="Technical",
            difficulty="Intermediate",
            is_follow_up=False,
            topic=f"Topic {i+1}",
            candidate_answer=f"Answer {i+1}",
        )
        for i in range(8)
    ]
    ctx = build_conversation_context(turns, mem)
    assert "EARLIER INTERVIEW SUMMARY" in ctx
    assert "RECENT CONVERSATION" in ctx


def test_opening_and_followup_turn_generation(isolated_env):
    mock_llm = isolated_env["mock_llm"]
    resume = ParsedResume(
        candidate_name="Aarav Sharma",
        technical_skills=["Python", "Scikit-learn"],
        projects=[ProjectDetail(name="Flight Price Prediction", technologies=["Python", "Scikit-learn"])],
    )
    jd = ParsedJobDescription(job_title="Junior Data Scientist", required_skills=["Python", "Machine Learning"])
    compat = CompatibilityAnalysis(
        match_percentage=80.0,
        matching_skills=["Python"],
        missing_skills=["Docker"],
        private_interviewer_brief="Probe Flight Price Prediction.",
    )
    blueprint = build_question_blueprint(resume, jd, compat, "Mixed", 5)
    mem = init_memory_state("Intermediate", blueprint, compat.private_interviewer_brief)

    opening = asyncio.run(
        generate_opening_turn(
            resume=resume,
            jd=jd,
            compatibility=compat,
            memory=mem,
            interview_type="Mixed",
            interview_style="Professional",
            total_questions=5,
            duration_minutes=20,
            llm_client=mock_llm,
        )
    )
    assert "Aarav" in opening.interviewer_message
    assert opening.is_follow_up is False

    turn1 = InterviewTurn(
        session_id="s1",
        turn_index=0,
        question_number=1,
        interviewer_message=opening.interviewer_message,
        question_type=opening.question_type,
        difficulty=opening.difficulty,
        is_follow_up=False,
        topic=opening.topic,
        candidate_answer="I used machine learning to predict flight prices.",
    )
    followup = asyncio.run(
        generate_next_turn(
            resume=resume,
            jd=jd,
            compatibility=compat,
            turns=[turn1],
            memory=mem,
            interview_type="Mixed",
            interview_style="Professional",
            total_questions=5,
            llm_client=mock_llm,
        )
    )
    assert followup.is_follow_up is True
    assert "algorithm" in followup.interviewer_message.lower()
