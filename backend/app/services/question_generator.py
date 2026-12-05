"""Generates a personalized interview question blueprint grounded in Resume, JD, and Config."""

from __future__ import annotations

from typing import Dict, List

from app.schemas import CompatibilityAnalysis, ParsedJobDescription, ParsedResume


def build_question_blueprint(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    compatibility: CompatibilityAnalysis,
    interview_type: str,
    total_questions: int,
) -> List[Dict[str, str]]:
    """Create a balanced list of personalized topics/categories for the interview."""
    project_topics = [
        {
            "category": "Resume-Project",
            "topic": f"Project: {p.name}",
            "seed_hint": (
                f"Ask about {p.name} ({', '.join(p.technologies[:4])}). "
                f"Sample angles: {'; '.join(p.interviewer_questions[:2])}"
            ),
        }
        for p in resume.projects
    ]

    jd_skill_topics = [
        {
            "category": "JD-Technical",
            "topic": f"Core Skill: {skill}",
            "seed_hint": f"Assess practical understanding of '{skill}' required for {jd.job_title}.",
        }
        for skill in (jd.required_skills[:5] + jd.tools_and_technologies[:3])
    ]

    gap_topics = [
        {
            "category": "Scenario",
            "topic": f"Gap & Scenario: {area[:60]}",
            "seed_hint": f"Present a realistic workplace scenario probing: {area}",
        }
        for area in compatibility.struggle_areas[:3]
    ]

    behavioural_topics = [
        {
            "category": "Behavioural-STAR",
            "topic": "Teamwork & Conflict Resolution (STAR)",
            "seed_hint": "Ask a STAR behavioural question about collaboration, ownership, or resolving a setback.",
        },
        {
            "category": "Behavioural-STAR",
            "topic": "Handling Ambiguity or Tight Deadlines (STAR)",
            "seed_hint": "Ask for a specific Situation, Task, Action, Result example under pressure.",
        },
    ]

    hr_topics = [
        {
            "category": "HR",
            "topic": "Introduction & Motivation",
            "seed_hint": f"Ask candidate to introduce themselves and explain why they want {jd.job_title}.",
        },
        {
            "category": "HR",
            "topic": "Strengths, Growth Areas & Career Goals",
            "seed_hint": "Explore self-awareness, learning mindset, and role fit.",
        },
    ]

    if interview_type == "Technical":
        pool = project_topics + jd_skill_topics + gap_topics
    elif interview_type == "HR":
        pool = hr_topics + behavioural_topics + project_topics[:1]
    elif interview_type == "Behavioural":
        pool = behavioural_topics + hr_topics[:1] + gap_topics[:2]
    else:  # Mixed
        pool = []
        pool.extend(hr_topics[:1])
        pool.extend(project_topics[:2])
        pool.extend(jd_skill_topics[:3])
        pool.extend(gap_topics[:2])
        pool.extend(behavioural_topics[:2])
        pool.extend(hr_topics[1:])
        pool.extend(project_topics[2:])
        pool.extend(jd_skill_topics[3:])

    if not pool:
        pool = [
            {
                "category": "Technical",
                "topic": f"{jd.job_title} Fundamentals",
                "seed_hint": f"Explore foundational knowledge relevant to {jd.job_title}.",
            }
        ]

    # Cycle or trim to match total_questions so every question slot has guidance
    blueprint: List[Dict[str, str]] = []
    idx = 0
    while len(blueprint) < total_questions:
        item = pool[idx % len(pool)]
        blueprint.append(item)
        idx += 1
    return blueprint
