"""Job Description parser supporting pasted text or PDF/DOCX uploads."""

from __future__ import annotations

from typing import Dict, List, Optional

from app.config import settings
from app.prompts.templates import JD_PARSER_SYSTEM_PROMPT
from app.schemas import ParsedJobDescription
from app.services.llm_client import BaseLLMClient
from app.services.resume_parser import _dedupe_preserve_order, extract_deterministic_skills


ROLE_BASELINE_SKILLS: Dict[str, List[str]] = {
    "mern": ["MongoDB", "Express.js", "React", "Node.js", "JavaScript", "REST API", "HTML", "CSS", "Git"],
    "mean": ["MongoDB", "Express.js", "Angular", "Node.js", "TypeScript", "REST API", "Git"],
    "full stack": ["JavaScript", "React", "Node.js", "Python", "SQL", "REST API", "HTML", "CSS", "Git"],
    "fullstack": ["JavaScript", "React", "Node.js", "Python", "SQL", "REST API", "HTML", "CSS", "Git"],
    "data scientist": ["Python", "Pandas", "NumPy", "Scikit-learn", "Machine Learning", "SQL", "Git"],
    "machine learning": ["Python", "Scikit-learn", "PyTorch", "Pandas", "NumPy", "Machine Learning", "Git"],
    "ai engineer": ["Python", "LLM", "RAG", "FastAPI", "LangChain", "Transformers", "SQL", "Git"],
    "frontend": ["HTML", "CSS", "JavaScript", "React", "Tailwind CSS", "REST API", "Git"],
    "backend": ["Python", "Node.js", "FastAPI", "SQL", "PostgreSQL", "REST API", "Docker", "Git"],
    "python": ["Python", "FastAPI", "Django", "SQL", "REST API", "Pytest", "Git"],
    "react": ["React", "JavaScript", "TypeScript", "HTML", "CSS", "Tailwind CSS", "REST API", "Git"],
    "java": ["Java", "Spring Boot", "SQL", "REST API", "MySQL", "Git"],
    "devops": ["Docker", "Kubernetes", "Linux", "CI/CD", "AWS", "Git"],
}


def infer_baseline_skills_for_title(text: str) -> List[str]:
    lower = text.lower()
    matched: List[str] = []
    for kw, skills in ROLE_BASELINE_SKILLS.items():
        if kw in lower:
            matched.extend(skills)
    return _dedupe_preserve_order(matched)


class JobDescriptionError(Exception):
    """Raised when JD input is invalid or empty."""

    def __init__(self, code: str, message: str, recovery_steps=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.recovery_steps = recovery_steps or []


def validate_jd_text(raw_text: str) -> str:
    cleaned = (raw_text or "").strip()
    if len(cleaned) < 2:
        raise JobDescriptionError(
            code="EMPTY_JOB_DESCRIPTION",
            message="Please enter a job title, paste a job description, or upload a JD file/image.",
            recovery_steps=["Type at least a target job title (e.g., 'MERN Stack Developer') or upload a JD file/image."],
        )
    if len(cleaned) > settings.max_jd_text_length:
        cleaned = cleaned[: settings.max_jd_text_length]
    return cleaned


async def parse_job_description(
    jd_text: str,
    llm_client: BaseLLMClient,
    model_name: Optional[str] = None,
) -> ParsedJobDescription:
    """Parse pasted JD, uploaded JD file, or brief job title into structured requirements."""
    cleaned = validate_jd_text(jd_text)
    det_tools = extract_deterministic_skills(cleaned)
    baseline_skills = infer_baseline_skills_for_title(cleaned)

    is_short_title = len(cleaned) < 120 and len(cleaned.splitlines()) <= 2
    bounded_jd = cleaned[:10000]

    if is_short_title:
        user_prompt = (
            f"The candidate entered ONLY a brief job title / target role: '{bounded_jd}'.\n"
            "Generate a realistic, standard entry-to-mid level requirement profile for this role, "
            "listing the core required_skills, preferred_skills, tools_and_technologies, "
            "responsibilities, technical_requirements, and summary.\n"
            + (
                f"Include relevant core stack skills such as: {', '.join(baseline_skills)}.\n"
                if baseline_skills
                else ""
            )
        )
    else:
        user_prompt = (
            "Analyze the following Job Description and extract its structured requirements.\n\n"
            f"JOB DESCRIPTION:\n{bounded_jd}"
        )

    parsed = await llm_client.generate_json(
        system_prompt=JD_PARSER_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema_model=ParsedJobDescription,
        model_name=model_name,
        temperature=0.15,
    )

    if is_short_title and (not parsed.job_title or parsed.job_title == "Target Role"):
        parsed.job_title = cleaned.title()

    if is_short_title and baseline_skills:
        parsed.required_skills = _dedupe_preserve_order(parsed.required_skills + baseline_skills)
    else:
        parsed.required_skills = _dedupe_preserve_order(parsed.required_skills)

    parsed.preferred_skills = _dedupe_preserve_order(parsed.preferred_skills)
    parsed.tools_and_technologies = _dedupe_preserve_order(
        parsed.tools_and_technologies + det_tools + (baseline_skills if is_short_title else [])
    )
    return parsed
