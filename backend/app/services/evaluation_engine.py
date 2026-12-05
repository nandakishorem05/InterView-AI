"""Answer evaluation and comprehensive final interview report engine."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.models import InterviewSession, InterviewTurn
from app.prompts.templates import ANSWER_EVALUATOR_SYSTEM_PROMPT, FINAL_REPORT_SYSTEM_PROMPT
from app.schemas import (
    AnswerEvaluationOutput,
    CompatibilityAnalysis,
    FinalReportResponse,
    LearningResource,
    ParsedJobDescription,
    ParsedResume,
    QuestionReportItem,
)
from app.services.llm_client import BaseLLMClient


async def evaluate_single_answer(
    turn: InterviewTurn,
    resume: ParsedResume,
    jd: ParsedJobDescription,
    llm_client: BaseLLMClient,
    model_name: Optional[str] = None,
) -> AnswerEvaluationOutput:
    """Evaluate one question-answer pair semantically (not by naive keyword matching)."""
    payload = {
        "question": turn.interviewer_message,
        "question_type": turn.question_type,
        "topic": turn.topic,
        "difficulty": turn.difficulty,
        "candidate_answer": turn.candidate_answer or "",
        "target_job_title": jd.job_title,
        "required_skills": jd.required_skills[:10],
        "candidate_projects": [p.name for p in resume.projects],
        "candidate_skills": resume.technical_skills[:15],
    }

    return await llm_client.generate_json(
        system_prompt=ANSWER_EVALUATOR_SYSTEM_PROMPT,
        user_prompt=f"Evaluate this interview answer:\n{json.dumps(payload, indent=2)}",
        schema_model=AnswerEvaluationOutput,
        model_name=model_name,
        temperature=0.2,
    )


class _FinalSynthesisLLM(BaseModel):
    weak_technical_areas: List[str] = Field(default_factory=list)
    topics_to_study: List[str] = Field(default_factory=list)
    recommended_learning_resources: List[LearningResource] = Field(default_factory=list)
    final_interviewer_feedback: str = ""
    hiring_readiness_assessment: str = ""


def _avg(values: List[float], fallback: float) -> float:
    if not values:
        return round(fallback, 1)
    return round(sum(values) / len(values), 1)


def compute_dimension_scores(turns: List[InterviewTurn]) -> Dict[str, float]:
    """Deterministically compute 0-100 category scores from per-answer rubric evaluations."""
    evals = [t.evaluation for t in turns if t.candidate_answer is not None and t.evaluation is not None]
    if not evals:
        return {
            "overall_score": 0.0,
            "technical_knowledge_score": 0.0,
            "communication_score": 0.0,
            "problem_solving_score": 0.0,
            "resume_project_score": 0.0,
            "jd_relevance_score": 0.0,
            "hr_behavioural_score": 0.0,
        }

    overall_10 = _avg([e.score for e in evals], 0.0)
    tech_10 = _avg([e.technical_correctness for e in evals], overall_10)
    comm_10 = _avg([(e.communication + e.clarity) / 2.0 for e in evals], overall_10)
    prob_10 = _avg([(e.depth + e.practical_knowledge) / 2.0 for e in evals], overall_10)
    rel_10 = _avg([e.relevance for e in evals], overall_10)

    proj_scores = [
        t.evaluation.score
        for t in turns
        if t.evaluation is not None and "project" in (t.question_type + " " + t.topic).lower()
    ]
    hr_scores = [
        t.evaluation.score
        for t in turns
        if t.evaluation is not None
        and any(k in t.question_type.lower() for k in ("hr", "behavioural", "behavioral", "star"))
    ]

    resume_proj_10 = _avg(proj_scores, overall_10)
    hr_behav_10 = _avg(hr_scores, comm_10)

    return {
        "overall_score": round(overall_10 * 10.0, 1),
        "technical_knowledge_score": round(tech_10 * 10.0, 1),
        "communication_score": round(comm_10 * 10.0, 1),
        "problem_solving_score": round(prob_10 * 10.0, 1),
        "resume_project_score": round(resume_proj_10 * 10.0, 1),
        "jd_relevance_score": round(rel_10 * 10.0, 1),
        "hr_behavioural_score": round(hr_behav_10 * 10.0, 1),
    }


def _format_duration(started_at: Optional[datetime], ended_at: Optional[datetime]) -> str:
    if not started_at:
        return "N/A"
    end = ended_at or datetime.now(timezone.utc)
    # Normalize timezone-naive SQLite timestamps safely
    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    secs = max(0, int((end - started_at).total_seconds()))
    mins, rem = divmod(secs, 60)
    return f"{mins}m {rem}s"


async def build_final_report(
    session: InterviewSession,
    resume: ParsedResume,
    jd: ParsedJobDescription,
    compatibility: CompatibilityAnalysis,
    llm_client: BaseLLMClient,
    model_name: Optional[str] = None,
) -> FinalReportResponse:
    """Compile deterministic scores + question breakdown + LLM holistic synthesis."""
    answered_turns = [t for t in session.turns if t.candidate_answer is not None and t.evaluation is not None]
    scores = compute_dimension_scores(session.turns)

    question_items: List[QuestionReportItem] = []
    for t in answered_turns:
        ev = t.evaluation
        question_items.append(
            QuestionReportItem(
                question_number=t.question_number,
                question=t.interviewer_message,
                question_type=t.question_type,
                topic=t.topic,
                difficulty=t.difficulty,
                is_follow_up=t.is_follow_up,
                candidate_answer=t.candidate_answer or "",
                score=ev.score,
                strengths=list(ev.strengths_json or []),
                missing_points=list(ev.missing_points_json or []),
                improvements=list(ev.improvements_json or []),
                suggested_improved_answer=ev.stronger_answer_example or "",
            )
        )

    synthesis_payload = {
        "candidate_name": resume.candidate_name or session.candidate_name or "Candidate",
        "target_job_title": jd.job_title,
        "scores_out_of_100": scores,
        "missing_jd_skills": compatibility.missing_skills,
        "struggle_areas": compatibility.struggle_areas,
        "question_summaries": [
            {
                "q": item.question,
                "topic": item.topic,
                "score": item.score,
                "missing_points": item.missing_points,
            }
            for item in question_items
        ],
    }

    synthesis = await llm_client.generate_json(
        system_prompt=FINAL_REPORT_SYSTEM_PROMPT,
        user_prompt=f"Synthesize the final interview feedback report:\n{json.dumps(synthesis_payload, indent=2)}",
        schema_model=_FinalSynthesisLLM,
        model_name=model_name,
        temperature=0.25,
    )

    date_str = (session.started_at or session.created_at).strftime("%Y-%m-%d %H:%M UTC")
    duration_str = _format_duration(session.started_at, session.ended_at)

    return FinalReportResponse(
        session_id=session.id,
        candidate_name=resume.candidate_name or session.candidate_name or "Candidate",
        target_job_title=jd.job_title,
        interview_date=date_str,
        interview_duration=duration_str,
        total_questions=session.total_questions,
        questions_answered=len(question_items),
        overall_score=scores["overall_score"],
        technical_knowledge_score=scores["technical_knowledge_score"],
        communication_score=scores["communication_score"],
        problem_solving_score=scores["problem_solving_score"],
        resume_project_score=scores["resume_project_score"],
        jd_relevance_score=scores["jd_relevance_score"],
        hr_behavioural_score=scores["hr_behavioural_score"],
        question_evaluations=question_items,
        weak_technical_areas=synthesis.weak_technical_areas,
        topics_to_study=synthesis.topics_to_study,
        recommended_learning_resources=synthesis.recommended_learning_resources,
        final_interviewer_feedback=synthesis.final_interviewer_feedback,
        hiring_readiness_assessment=synthesis.hiring_readiness_assessment,
        pdf_available=True,
    )
