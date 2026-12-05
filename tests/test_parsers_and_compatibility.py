"""Tests for resume/JD parsing, compatibility matching, and Ollama client error resilience."""

import asyncio
import pytest

from app.schemas import ParsedJobDescription, ParsedResume, ProjectDetail
from app.services.compatibility_engine import compute_skill_overlap
from app.services.jd_parser import JobDescriptionError, validate_jd_text
from app.services.llm_client import OllamaLLMClient, extract_json_object
from app.services.resume_parser import extract_deterministic_skills, infer_candidate_name, redact_pii_for_logs


def test_extract_deterministic_skills_and_pii_redaction():
    sample = (
        "Aarav Sharma\naa@example.com | +91 9876543210\n"
        "Skills: Python, Pandas, Scikit-learn, FastAPI, SQL, RAG, Ollama"
    )
    skills = extract_deterministic_skills(sample)
    assert "Python" in skills
    assert "Scikit-learn" in skills
    assert "FastAPI" in skills
    assert "RAG" in skills

    assert infer_candidate_name(sample) == "Aarav Sharma"
    redacted = redact_pii_for_logs(sample)
    assert "aa@example.com" not in redacted
    assert "9876543210" not in redacted


def test_jd_validation_rejects_empty_text():
    with pytest.raises(JobDescriptionError) as exc:
        validate_jd_text("too short")
    assert exc.value.code == "EMPTY_JOB_DESCRIPTION"


def test_compute_skill_overlap_with_aliases():
    resume = ParsedResume(
        technical_skills=["Python", "sklearn", "Postgres"],
        projects=[ProjectDetail(name="ML App", technologies=["Pandas", "NumPy"])],
    )
    jd = ParsedJobDescription(
        job_title="Data Scientist",
        required_skills=["Python", "Scikit-learn", "PostgreSQL", "Docker"],
        tools_and_technologies=["Pandas"],
    )
    matching, missing, pct = compute_skill_overlap(resume, jd, "Python sklearn Postgres Pandas NumPy")
    assert "Python" in matching
    assert "Scikit-learn" in matching
    assert "PostgreSQL" in matching
    assert "Docker" in missing
    assert 0 < pct <= 100


def test_extract_json_object_from_markdown_fence():
    raw = "Here is the JSON:\n```json\n{\"hello\": \"world\", \"score\": 9}\n```"
    parsed = extract_json_object(raw)
    assert parsed["hello"] == "world"
    assert parsed["score"] == 9


def test_ollama_unreachable_status_reports_clear_recovery():
    client = OllamaLLMClient(base_url="http://127.0.0.1:59999", default_model="qwen2.5:3b", timeout_seconds=1)
    status = asyncio.run(client.check_status())
    assert status.ollama_reachable is False
    assert status.status_code == "OLLAMA_NOT_RUNNING"
    assert len(status.recovery_steps) >= 2


def test_ollama_500_error_extracts_body_and_retries_lower_ctx(monkeypatch):
    import httpx
    from app.services.llm_client import LLMError

    calls = []

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json=None):
            calls.append(json["options"]["num_ctx"])
            return httpx.Response(
                500,
                json={"error": "model requires more system memory (2.6 GiB) than is available (1.8 GiB)"},
                request=httpx.Request("POST", url),
            )

    monkeypatch.setattr("app.services.llm_client.httpx.AsyncClient", FakeAsyncClient)
    client = OllamaLLMClient(base_url="http://127.0.0.1:11434", default_model="qwen2.5:3b")
    try:
        asyncio.run(client._chat_once("qwen2.5:3b", "sys", "usr", 0.2))
        assert False, "Expected LLMError"
    except LLMError as exc:
        assert exc.code == "OLLAMA_SERVER_ERROR"
        assert "more system memory" in exc.message
        assert calls == [4096, 2048]


def test_supabase_postgres_url_normalization_and_cloud_client_status():
    from app.config import Settings
    from app.services.llm_client import OpenAICompatibleLLMClient

    s = Settings(database_url="postgres://user:pass@aws-0.pooler.supabase.com:6543/postgres")
    assert s.effective_database_url.startswith("postgresql+psycopg://")

    missing_key_client = OpenAICompatibleLLMClient(api_key="", default_model="llama-3.1-8b-instant")
    st_missing = asyncio.run(missing_key_client.check_status())
    assert st_missing.ollama_reachable is False
    assert st_missing.status_code == "API_KEY_MISSING"

    ready_client = OpenAICompatibleLLMClient(api_key="test-key", default_model="llama-3.1-8b-instant")
    st_ready = asyncio.run(ready_client.check_status())
    assert st_ready.ollama_reachable is True
    assert st_ready.status_code == "READY"
