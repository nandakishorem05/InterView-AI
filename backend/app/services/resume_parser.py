"""Resume parser combining deterministic NLP/regex extraction with local LLM structuring."""

from __future__ import annotations

import re
from typing import List, Optional

from app.prompts.templates import RESUME_PARSER_SYSTEM_PROMPT
from app.schemas import ParsedResume, ProjectDetail
from app.services.llm_client import BaseLLMClient


KNOWN_TECH_SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "SQL",
    "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Supabase", "Firebase",
    "React", "Next.js", "Vue", "Angular", "Tailwind CSS", "Bootstrap", "HTML", "CSS",
    "FastAPI", "Django", "Flask", "Node.js", "Express", "Express.js", "Spring Boot",
    "MERN", "Redux", "Mongoose", "JWT", "Vercel", "Render",
    "Pandas", "NumPy", "Scikit-learn", "TensorFlow", "PyTorch", "Keras", "XGBoost",
    "LightGBM", "Machine Learning", "Deep Learning", "NLP", "Computer Vision",
    "LangChain", "RAG", "LLM", "Hugging Face", "Transformers", "Ollama",
    "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Git", "GitHub", "Linux",
    "Power BI", "Tableau", "Excel", "Matplotlib", "Seaborn", "Plotly",
    "Pytest", "REST API", "GraphQL", "CI/CD", "Microservices",
]

PROJECT_HEADING_RE = re.compile(
    r"^(?:\d+[.)]\s*)?(?:key\s+|academic\s+|personal\s+|major\s+|mini\s+|capstone\s+|featured\s+|selected\s+)?projects?(?:\s*[:\-])?$",
    re.IGNORECASE,
)
OTHER_SECTION_RE = re.compile(
    r"^(?:\d+[.)]\s*)?(?:education|experience|work\s+experience|employment|internships?|skills|technical\s+skills|soft\s+skills|certifications?|achievements?|awards?|summary|profile|objective|languages?|hobbies|interests|references|declaration|publications?)(?:\s*[:\-])?$",
    re.IGNORECASE,
)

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


def extract_project_section_blocks(text: str) -> List[ProjectDetail]:
    """Deterministically detect project entries from a Projects section as a reliable fallback."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    in_projects = False
    section_lines: List[str] = []

    for ln in lines:
        cleaned = ln.strip("•-* ").strip()
        if PROJECT_HEADING_RE.match(cleaned):
            in_projects = True
            continue
        if in_projects and OTHER_SECTION_RE.match(cleaned):
            break
        if in_projects:
            section_lines.append(ln)

    if not section_lines:
        return []

    blocks: List[List[str]] = []
    current: List[str] = []
    for ln in section_lines:
        is_bullet = ln.startswith(("•", "-", "*")) and not re.match(r"^[-*•]\s*\d+[.)]", ln)
        is_numbered = bool(re.match(r"^\d+[.)]\s+\S", ln))
        is_tech_line = bool(re.match(r"^(?:tech\s*stack|technologies|tools|stack|built\s+with)\s*[:\-]", ln, re.IGNORECASE))

        if is_numbered:
            if current:
                blocks.append(current)
            current = [re.sub(r"^\d+[.)]\s+", "", ln)]
        elif not is_bullet and not is_tech_line and len(ln) <= 85 and (
            not current or len(current) >= 2
        ) and not ln.endswith("."):
            if current:
                blocks.append(current)
            current = [ln]
        else:
            current.append(ln.lstrip("•-* ").strip())

    if current:
        blocks.append(current)

    details: List[ProjectDetail] = []
    for blk in blocks[:8]:
        raw_title = blk[0]
        # Handle "Title | React, Node" or "Title - Description"
        if "|" in raw_title:
            title_part, rest = raw_title.split("|", 1)
            name = title_part.strip()
            body_lines = [rest.strip()] + blk[1:]
        else:
            name = raw_title[:90]
            body_lines = blk[1:]

        if not name or len(name) < 3:
            continue
        blob = "\n".join(blk)
        techs = extract_deterministic_skills(blob)
        summary = " ".join(body_lines).strip()
        details.append(
            ProjectDetail(
                name=name,
                problem_solved=summary[:300],
                technologies=techs,
                contribution="Built and implemented as described in resume",
                implementation_details=summary[:400],
                technical_concepts=techs[:4],
                possible_limitations=["Scalability, edge-case validation, and automated test coverage"],
                interviewer_questions=[
                    f"Tell me about your {name} project—what problem does it solve?",
                    f"What technical challenges did you face while building {name}?",
                ],
            )
        )
    return details


async def parse_resume_text(
    resume_text: str,
    llm_client: BaseLLMClient,
    model_name: Optional[str] = None,
) -> ParsedResume:
    """Parse raw resume text into a grounded, validated ParsedResume schema."""
    det_skills = extract_deterministic_skills(resume_text)
    det_name = infer_candidate_name(resume_text)
    det_projects = extract_project_section_blocks(resume_text)

    # Bound resume text length sent to local LLM context safely
    bounded_text = resume_text[:14000]
    project_hint = ""
    if det_projects:
        project_hint = (
            "\nDETECTED PROJECT TITLES IN RESUME (ensure all of these are included in 'projects'): "
            + ", ".join(p.name for p in det_projects)
            + "\n"
        )

    user_prompt = (
        "Analyze the following resume text and extract all factual sections.\n"
        "Pay special attention to EVERY project listed, capturing problem solved, technologies, "
        "candidate contribution, implementation details, technical concepts, possible limitations, "
        "and likely interviewer questions.\n"
        "Remember: NEVER invent details not present in the resume.\n"
        f"{project_hint}\n"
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

    # Deterministic fallback if LLM overlooked the Projects section
    if not parsed.projects and det_projects:
        parsed.projects = det_projects

    # Merge any deterministic skills explicitly found in text that LLM might have omitted
    parsed.technical_skills = _dedupe_preserve_order(parsed.technical_skills + det_skills)
    parsed.soft_skills = _dedupe_preserve_order(parsed.soft_skills)
    parsed.certifications = _dedupe_preserve_order(parsed.certifications)
    parsed.achievements = _dedupe_preserve_order(parsed.achievements)

    return parsed
