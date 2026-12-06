"""Human-like AI Interviewer engine orchestrating dynamic questions and follow-ups."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from app.models import InterviewTurn
from app.prompts.templates import INTERVIEWER_SYSTEM_PROMPT
from app.schemas import (
    CompatibilityAnalysis,
    InterviewerLLMResponse,
    ParsedJobDescription,
    ParsedResume,
)
from app.services.conversation_manager import (
    build_conversation_context,
    peek_next_blueprint_item,
    update_memory_after_turn,
)
from app.services.llm_client import BaseLLMClient


def _compact_resume_context(resume: ParsedResume) -> Dict[str, Any]:
    return {
        "candidate_name": resume.candidate_name or "Candidate",
        "education": [e.model_dump() for e in resume.education[:3]],
        "experience": [
            {"role": e.role, "company": e.company, "duration": e.duration, "highlights": e.highlights[:3]}
            for e in (resume.work_experience + resume.internships)[:4]
        ],
        "technical_skills": resume.technical_skills[:25],
        "projects": [
            {
                "name": p.name,
                "problem_solved": p.problem_solved,
                "technologies": p.technologies,
                "contribution": p.contribution,
                "implementation_details": p.implementation_details,
                "technical_concepts": p.technical_concepts[:5],
            }
            for p in resume.projects[:5]
        ],
        "certifications": resume.certifications[:6],
    }


async def generate_opening_turn(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    compatibility: CompatibilityAnalysis,
    memory: Dict[str, Any],
    interview_type: str,
    interview_style: str,
    total_questions: int,
    duration_minutes: int,
    llm_client: BaseLLMClient,
    model_name: Optional[str] = None,
    local_greeting: Optional[str] = None,
) -> InterviewerLLMResponse:
    """Generate Turn 0: natural human greeting, process intro, and first tailored question."""
    first_topic = peek_next_blueprint_item(memory) or {
        "category": "Resume-Project" if resume.projects else "HR",
        "topic": "Introduction & Background",
        "seed_hint": "Greet candidate and ask a warm, relevant opening question.",
    }
    greeting_phrase = (local_greeting or "Hello").strip()

    prompt_payload = {
        "turn_phase": "OPENING",
        "time_appropriate_greeting": greeting_phrase,
        "interview_config": {
            "interview_type": interview_type,
            "interview_style": interview_style,
            "difficulty": memory.get("current_difficulty", "Intermediate"),
            "total_questions": total_questions,
            "duration_minutes": duration_minutes,
        },
        "candidate_profile": _compact_resume_context(resume),
        "target_job": {
            "job_title": jd.job_title,
            "required_skills": jd.required_skills[:12],
            "responsibilities": jd.responsibilities[:5],
        },
        "private_interviewer_brief": compatibility.private_interviewer_brief,
        "suggested_first_topic": first_topic,
        "instruction": (
            f"Greet the candidate warmly using '{greeting_phrase}' by name (if known), briefly explain that this is a "
            f"{interview_type} practice interview (~{total_questions} questions, {duration_minutes} mins) "
            "with dynamic follow-ups, and smoothly ask ONE personalized opening question."
        ),
    }

    response = await llm_client.generate_json(
        system_prompt=INTERVIEWER_SYSTEM_PROMPT,
        user_prompt=json.dumps(prompt_payload, indent=2),
        schema_model=InterviewerLLMResponse,
        model_name=model_name,
        temperature=0.45,
    )
    response.is_follow_up = False
    if response.next_action == "end_interview":
        response.next_action = "ask_question"
    return response


async def generate_next_turn(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    compatibility: CompatibilityAnalysis,
    turns: List[InterviewTurn],
    memory: Dict[str, Any],
    interview_type: str,
    interview_style: str,
    total_questions: int,
    llm_client: BaseLLMClient,
    model_name: Optional[str] = None,
    force_end: bool = False,
) -> InterviewerLLMResponse:
    """Analyze candidate's latest answer and decide follow-up, clarification, challenge, or next topic."""
    answered_count = sum(1 for t in turns if t.candidate_answer is not None)
    last_turn = turns[-1]
    next_q_num = len(turns) + 1

    should_end = force_end or answered_count >= total_questions
    active_thread = memory.get("active_thread", {})
    can_follow_up = active_thread.get("followup_count", 0) < active_thread.get("max_followups", 2)
    next_blueprint = peek_next_blueprint_item(memory)

    if should_end:
        phase_instruction = (
            "The interview has reached its target question/time limit. Acknowledge the candidate's "
            "final answer naturally, thank them for their time, explain that their detailed evaluation "
            "report is ready, and set next_action='end_interview' and question_type='Closing'. Do NOT ask another question."
        )
    else:
        phase_instruction = (
            f"Evaluate the candidate's latest answer ('{last_turn.candidate_answer}') carefully. "
            f"You are on question {next_q_num} of {total_questions}. "
            + (
                "If the latest answer is brief, vague, mentions an interesting technical choice (like a model, "
                "chunking strategy, database, or architecture), or contains an inaccuracy, ask a focused "
                "follow-up / clarification / polite challenge on the SAME topic. "
                if can_follow_up
                else "You have already asked enough follow-ups on the current topic; transition smoothly to the next suggested topic. "
            )
            + "Ask ONLY ONE question."
        )

    prompt_payload = {
        "turn_phase": "CLOSING" if should_end else "ACTIVE_INTERVIEW",
        "question_number": next_q_num,
        "total_questions": total_questions,
        "interview_config": {
            "interview_type": interview_type,
            "interview_style": interview_style,
            "current_difficulty": memory.get("current_difficulty", "Intermediate"),
        },
        "candidate_profile": _compact_resume_context(resume),
        "target_job_title": jd.job_title,
        "private_interviewer_brief": compatibility.private_interviewer_brief,
        "conversation_context": build_conversation_context(turns, memory),
        "latest_question": last_turn.interviewer_message,
        "latest_candidate_answer": last_turn.candidate_answer,
        "can_follow_up_current_topic": can_follow_up and not should_end,
        "next_suggested_topic": next_blueprint,
        "instruction": phase_instruction,
    }

    response = await llm_client.generate_json(
        system_prompt=INTERVIEWER_SYSTEM_PROMPT,
        user_prompt=json.dumps(prompt_payload, indent=2),
        schema_model=InterviewerLLMResponse,
        model_name=model_name,
        temperature=0.45,
    )

    if should_end:
        response.next_action = "end_interview"
        response.question_type = "Closing"

    # Update persistent conversation memory
    update_memory_after_turn(
        memory=memory,
        topic=response.topic,
        is_follow_up=response.is_follow_up,
        eval_internal=response.evaluation_internal,
    )
    return response
