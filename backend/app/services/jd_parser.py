"""Job Description parser supporting pasted text or PDF/DOCX uploads."""

from __future__ import annotations

from typing import Optional

from app.config import settings
from app.prompts.templates import JD_PARSER_SYSTEM_PROMPT
from app.schemas import ParsedJobDescription
from app.services.llm_client import BaseLLMClient
from app.services.resume_parser import _dedupe_preserve_order, extract_deterministic_skills


class JobDescriptionError(Exception):
    """Raised when JD input is invalid or empty."""

    def __init__(self, code: str, message: str, recovery_steps=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.recovery_steps = recovery_steps or []


def validate_jd_text(raw_text: str) -> str:
    cleaned = (raw_text or "").strip()
    if len(cleaned) < 30:
        raise JobDescriptionError(
            code="EMPTY_JOB_DESCRIPTION",
            message="The job description is empty or too short (minimum 30 characters required).",
            recovery_steps=["Paste the complete job description or upload a PDF/DOCX JD file."],
        )
    if len(cleaned) > settings.max_jd_text_length:
        cleaned = cleaned[: settings.max_jd_text_length]
    return cleaned


async def parse_job_description(
    jd_text: str,
    llm_client: BaseLLMClient,
    model_name: Optional[str] = None,
) -> ParsedJobDescription:
    """Parse raw job description text into structured requirements."""
    cleaned = validate_jd_text(jd_text)
    det_tools = extract_deterministic_skills(cleaned)

    bounded_jd = cleaned[:10000]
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

    parsed.required_skills = _dedupe_preserve_order(parsed.required_skills)
    parsed.preferred_skills = _dedupe_preserve_order(parsed.preferred_skills)
    parsed.tools_and_technologies = _dedupe_preserve_order(parsed.tools_and_technologies + det_tools)
    return parsed
