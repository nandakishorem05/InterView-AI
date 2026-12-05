"""Resume parser combining deterministic NLP/regex extraction with local LLM structuring."""

from __future__ import annotations

import re
from typing import List, Optional

from app.prompts.templates import RESUME_PARSER_SYSTEM_PROMPT
from app.schemas import ParsedResume
from app.services.llm_client import BaseLLMClient


KNOWN_TECH_SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "SQL",
    "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis",
    "React", "Next.js", "Vue", "Angular", "Tailwind CSS", "HTML", "CSS",
    "FastAPI", "Django", "Flask", "Node.js", "Express", "Spring Boot",
    "Pandas", "NumPy", "Scikit-learn", "TensorFlow", "PyTorch", "Keras", "XGBoost",
    "LightGBM", "Machine Learning", "Deep Learning", "NLP", "Computer Vision",
    "LangChain", "RAG", "LLM", "Hugging Face", "Transformers", "Ollama",
    "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Git", "GitHub", "Linux",
    "Power BI", "Tableau", "Excel", "Matplotlib", "Seaborn", "Plotly",
    "Pytest", "REST API", "GraphQL", "CI/CD", "Microservices",
]

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4}")


def redact_pii_for_logs(text: str) -> str:
    """Redact emails and phone numbers before any diagnostic logging."""
    masked = EMAIL_RE.sub("[EMAIL_REDACTED]", text)
    masked = PHONE_RE.sub("[PHONE_REDACTED]", masked)
    return masked


def extract_deterministic_skills(text: str) -> List[str]:
    """Scan text for well-known technical skills using word-boundary aware regex."""
    found: List[str] = []
    lower_text = text.lower()
    for skill in KNOWN_TECH_SKILLS:
        escaped = re.escape(skill.lower())
        pattern = rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"
        if re.search(pattern, lower_text):
            found.append(skill)
    return found


def infer_candidate_name(text: str) -> Optional[str]:
    """Heuristic extraction of candidate name from the first few non-contact lines."""
    for line in text.splitlines()[:6]:
        cleaned = line.strip()
        if not cleaned or len(cleaned) > 50:
            continue
        if any(tok in cleaned.lower() for tok in ["resume", "curriculum", "cv", "@", "http", "phone", "linkedin", "github"]):
            continue
        words = cleaned.split()
        if 2 <= len(words) <= 4 and all(re.match(r"^[A-Za-z][A-Za-z.'-]*$", w) for w in words):
            return cleaned
    return None


def _dedupe_preserve_order(items: List[str]) -> List[str]:
    seen = set()
    result = []
    for item in items:
        norm = item.strip()
        if not norm:
            continue
        key = norm.lower()
        if key not in seen:
            seen.add(key)
            result.append(norm)
    return result


async def parse_resume_text(
    resume_text: str,
    llm_client: BaseLLMClient,
    model_name: Optional[str] = None,
) -> ParsedResume:
    """Parse raw resume text into a grounded, validated ParsedResume schema."""
    det_skills = extract_deterministic_skills(resume_text)
    det_name = infer_candidate_name(resume_text)

    # Bound resume text length sent to local LLM context safely
    bounded_text = resume_text[:14000]

    user_prompt = (
        "Analyze the following resume text and extract all factual sections.\n"
        "Pay special attention to EVERY project listed, capturing problem solved, technologies, "
        "candidate contribution, implementation details, technical concepts, possible limitations, "
        "and likely interviewer questions.\n"
        "Remember: NEVER invent details not present in the resume.\n\n"
        f"RESUME TEXT:\n{bounded_text}"
    )

    parsed = await llm_client.generate_json(
        system_prompt=RESUME_PARSER_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema_model=ParsedResume,
        model_name=model_name,
        temperature=0.15,
    )

    if not parsed.candidate_name and det_name:
        parsed.candidate_name = det_name

    # Merge any deterministic skills explicitly found in text that LLM might have omitted
    parsed.technical_skills = _dedupe_preserve_order(parsed.technical_skills + det_skills)
    parsed.soft_skills = _dedupe_preserve_order(parsed.soft_skills)
    parsed.certifications = _dedupe_preserve_order(parsed.certifications)
    parsed.achievements = _dedupe_preserve_order(parsed.achievements)

    return parsed
