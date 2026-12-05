"""Resume vs. Job Description compatibility analysis engine."""

from __future__ import annotations

import json
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel, Field
from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.prompts.templates import COMPATIBILITY_SYSTEM_PROMPT
from app.schemas import CompatibilityAnalysis, ParsedJobDescription, ParsedResume
from app.services.llm_client import BaseLLMClient


SKILL_ALIASES: Dict[str, str] = {
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "ml": "machine learning",
    "dl": "deep learning",
    "ai": "artificial intelligence",
    "genai": "generative ai",
    "postgres": "postgresql",
    "node": "node.js",
    "nodejs": "node.js",
    "reactjs": "react",
    "tailwind": "tailwind css",
    "rest": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "hf": "hugging face",
    "retrieval augmented generation": "rag",
}


def normalize_skill(skill: str) -> str:
    cleaned = " ".join(skill.lower().strip().split())
    return SKILL_ALIASES.get(cleaned, cleaned)


def compute_skill_overlap(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    resume_raw_text: str,
) -> Tuple[List[str], List[str], float]:
    """Deterministically match candidate skills/projects against JD requirements."""
    candidate_pool: List[str] = list(resume.technical_skills)
    for proj in resume.projects:
        candidate_pool.extend(proj.technologies)
    norm_candidate = {normalize_skill(s): s for s in candidate_pool if s.strip()}
    raw_lower = resume_raw_text.lower()

    jd_targets: List[str] = []
    seen_targets = set()
    for s in jd.required_skills + jd.tools_and_technologies + jd.preferred_skills:
        ns = normalize_skill(s)
        if ns and ns not in seen_targets:
            seen_targets.add(ns)
            jd_targets.append(s)

    matching: List[str] = []
    missing: List[str] = []

    for target in jd_targets:
        nt = normalize_skill(target)
        matched = False
        if nt in norm_candidate:
            matched = True
        elif nt in raw_lower:
            matched = True
        else:
            for cand_norm in norm_candidate:
                if fuzz.token_set_ratio(nt, cand_norm) >= 88:
                    matched = True
                    break
        if matched:
            matching.append(target)
        else:
            missing.append(target)

    # Combine skill coverage ratio (75%) + TF-IDF document cosine similarity (25%)
    skill_ratio = (len(matching) / len(jd_targets)) if jd_targets else 0.65
    tfidf_sim = 0.0
    try:
        jd_blob = " ".join(
            [jd.job_title, jd.summary] + jd.required_skills + jd.responsibilities + jd.tools_and_technologies
        )
        if resume_raw_text.strip() and jd_blob.strip():
            vec = TfidfVectorizer(stop_words="english")
            mat = vec.fit_transform([resume_raw_text, jd_blob])
            tfidf_sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
    except Exception:
        tfidf_sim = 0.0

    match_pct = round(min(100.0, max(5.0, (skill_ratio * 0.75 + min(1.0, tfidf_sim * 1.6) * 0.25) * 100.0)), 1)
    return matching, missing, match_pct


class _CompatibilityLLMOutput(BaseModel):
    relevant_projects: List[str] = Field(default_factory=list)
    relevant_experience: List[str] = Field(default_factory=list)
    technical_knowledge_required: List[str] = Field(default_factory=list)
    struggle_areas: List[str] = Field(default_factory=list)
    private_interviewer_brief: str = ""


async def analyze_compatibility(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    resume_raw_text: str,
    llm_client: BaseLLMClient,
    model_name: Optional[str] = None,
) -> CompatibilityAnalysis:
    """Produce deterministic + LLM compatibility analysis and private interviewer brief."""
    matching, missing, match_pct = compute_skill_overlap(resume, jd, resume_raw_text)

    prompt_payload = {
        "candidate_name": resume.candidate_name,
        "candidate_skills": resume.technical_skills,
        "candidate_projects": [
            {"name": p.name, "technologies": p.technologies, "problem": p.problem_solved}
            for p in resume.projects
        ],
        "candidate_experience": [
            {"role": e.role, "company": e.company, "duration": e.duration, "internship": e.is_internship}
            for e in (resume.work_experience + resume.internships)
        ],
        "target_job_title": jd.job_title,
        "required_skills": jd.required_skills,
        "preferred_skills": jd.preferred_skills,
        "responsibilities": jd.responsibilities[:8],
        "deterministic_matching_skills": matching,
        "deterministic_missing_skills": missing,
        "computed_match_percentage": match_pct,
    }

    llm_out = await llm_client.generate_json(
        system_prompt=COMPATIBILITY_SYSTEM_PROMPT,
        user_prompt=f"Analyze resume-to-JD compatibility:\n{json.dumps(prompt_payload, indent=2)}",
        schema_model=_CompatibilityLLMOutput,
        model_name=model_name,
        temperature=0.2,
    )

    return CompatibilityAnalysis(
        match_percentage=match_pct,
        matching_skills=matching,
        missing_skills=missing,
        relevant_projects=llm_out.relevant_projects,
        relevant_experience=llm_out.relevant_experience,
        technical_knowledge_required=llm_out.technical_knowledge_required,
        struggle_areas=llm_out.struggle_areas,
        private_interviewer_brief=llm_out.private_interviewer_brief,
    )
