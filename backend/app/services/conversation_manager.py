"""Stateful conversation memory manager for the human-like AI interviewer."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.models import InterviewTurn


DIFFICULTY_ORDER = ["Beginner", "Intermediate", "Advanced"]


def init_memory_state(
    initial_difficulty: str,
    blueprint: List[Dict[str, str]],
    private_brief: str,
) -> Dict[str, Any]:
    """Initialize persistent conversation memory stored on the InterviewSession."""
    return {
        "current_difficulty": initial_difficulty if initial_difficulty in DIFFICULTY_ORDER else "Intermediate",
        "consecutive_strong": 0,
        "consecutive_weak": 0,
        "covered_topics": [],
        "active_thread": {
            "topic": "",
            "followup_count": 0,
            "max_followups": 2,
        },
        "candidate_claims": [],
        "mistakes_or_gaps": [],
        "unclear_answers": [],
        "blueprint": blueprint,
        "blueprint_cursor": 0,
        "running_summary": "",
        "private_brief": private_brief,
    }


def adapt_difficulty(memory: Dict[str, Any], quality: str) -> str:
    """Dynamically adjust question difficulty based on candidate answer performance."""
    cur = memory.get("current_difficulty", "Intermediate")
    idx = DIFFICULTY_ORDER.index(cur) if cur in DIFFICULTY_ORDER else 1

    if quality == "strong":
        memory["consecutive_strong"] = memory.get("consecutive_strong", 0) + 1
        memory["consecutive_weak"] = 0
        if memory["consecutive_strong"] >= 2 and idx < len(DIFFICULTY_ORDER) - 1:
            idx += 1
            memory["consecutive_strong"] = 0
    elif quality == "weak":
        memory["consecutive_weak"] = memory.get("consecutive_weak", 0) + 1
        memory["consecutive_strong"] = 0
        if memory["consecutive_weak"] >= 2 and idx > 0:
            idx -= 1
            memory["consecutive_weak"] = 0
    else:
        memory["consecutive_strong"] = 0
        memory["consecutive_weak"] = 0

    memory["current_difficulty"] = DIFFICULTY_ORDER[idx]
    return memory["current_difficulty"]


def update_memory_after_turn(
    memory: Dict[str, Any],
    topic: str,
    is_follow_up: bool,
    eval_internal: Dict[str, Any],
) -> Dict[str, Any]:
    """Update tracked claims, mistakes, covered topics, and follow-up depth."""
    quality = str(eval_internal.get("previous_answer_quality", "partial")).lower()
    if quality in {"weak", "partial", "strong"}:
        adapt_difficulty(memory, quality)

    claims = eval_internal.get("noticed_claims") or []
    if isinstance(claims, list):
        existing_claims = set(memory.get("candidate_claims", []))
        for c in claims:
            if isinstance(c, str) and c.strip() and c.strip() not in existing_claims:
                memory.setdefault("candidate_claims", []).append(c.strip())
                existing_claims.add(c.strip())

    gaps = eval_internal.get("gaps_or_mistakes") or []
    if isinstance(gaps, list):
        for g in gaps:
            if isinstance(g, str) and g.strip():
                memory.setdefault("mistakes_or_gaps", []).append(g.strip())
                if quality == "weak":
                    memory.setdefault("unclear_answers", []).append(f"{topic}: {g.strip()}")

    # Keep bounded lists for token efficiency
    memory["candidate_claims"] = memory.get("candidate_claims", [])[-15:]
    memory["mistakes_or_gaps"] = memory.get("mistakes_or_gaps", [])[-12:]
    memory["unclear_answers"] = memory.get("unclear_answers", [])[-10:]

    thread = memory.get("active_thread", {"topic": "", "followup_count": 0, "max_followups": 2})
    if is_follow_up and thread.get("topic") == topic:
        thread["followup_count"] = thread.get("followup_count", 0) + 1
    else:
        if topic and topic not in memory.get("covered_topics", []):
            memory.setdefault("covered_topics", []).append(topic)
        thread = {"topic": topic, "followup_count": 0, "max_followups": 2}
        memory["blueprint_cursor"] = memory.get("blueprint_cursor", 0) + 1
    memory["active_thread"] = thread
    return memory


def peek_next_blueprint_item(memory: Dict[str, Any]) -> Optional[Dict[str, str]]:
    blueprint = memory.get("blueprint") or []
    cursor = memory.get("blueprint_cursor", 0)
    if not blueprint:
        return None
    return blueprint[cursor % len(blueprint)]


def build_conversation_context(turns: List[InterviewTurn], memory: Dict[str, Any]) -> str:
    """Construct a token-bounded history representation (summary of older + recent verbatim)."""
    if not turns:
        return "No prior questions asked yet. This is the start of the interview."

    older_turns = turns[:-6] if len(turns) > 6 else []
    recent_turns = turns[-6:]

    lines: List[str] = []
    if older_turns:
        summary_bits = []
        for t in older_turns:
            ans_snippet = (t.candidate_answer or "(no answer)")[:120].replace("\n", " ")
            summary_bits.append(f"Q{t.question_number} [{t.topic}]: {ans_snippet}")
        lines.append("EARLIER INTERVIEW SUMMARY:\n" + "\n".join(summary_bits))

    lines.append("RECENT CONVERSATION:")
    for t in recent_turns:
        lines.append(f"Interviewer (Q{t.question_number}, {t.question_type}, topic={t.topic}): {t.interviewer_message}")
        if t.candidate_answer is not None:
            lines.append(f"Candidate Answer: {t.candidate_answer}")

    if memory.get("candidate_claims"):
        lines.append("CLAIMS/TECH MENTIONED BY CANDIDATE: " + "; ".join(memory["candidate_claims"][-8:]))
    if memory.get("mistakes_or_gaps"):
        lines.append("NOTED GAPS/MISTAKES TO PROBE OR REMEMBER: " + "; ".join(memory["mistakes_or_gaps"][-5:]))
    if memory.get("covered_topics"):
        lines.append("TOPICS ALREADY COVERED (avoid repeating): " + ", ".join(memory["covered_topics"]))

    return "\n".join(lines)
