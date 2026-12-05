"""Application configuration using Pydantic Settings."""

from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or .env."""

    app_name: str = "INTERVIEWMATE AI"
    app_tagline: str = "Your Personal AI Interview Coach"
    debug: bool = False

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Local Ollama configuration (default zero-API mode)
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:3b"
    ollama_timeout_seconds: int = 120
    ollama_num_ctx: int = 4096

    # Optional Cloud OpenAI-compatible provider (e.g. Groq free tier for Render/Vercel portfolio deploy)
    llm_api_base: str = "https://api.groq.com/openai/v1"
    llm_api_key: str = ""
    llm_model: str = "llama-3.1-8b-instant"

    # Local storage & privacy
    database_url: str = f"sqlite:///{(BACKEND_ROOT / 'data' / 'interviewmate.db').as_posix()}"
    upload_dir: str = str(BACKEND_ROOT / "data" / "uploads")
    reports_dir: str = str(BACKEND_ROOT / "data" / "reports")
    max_upload_size_mb: int = 10
    max_jd_text_length: int = 30000

    # Optional local OCR & Voice
    tesseract_cmd: str = ""
    whisper_model_size: str = "base"
    whisper_device: str = "cpu"

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def effective_database_url(self) -> str:
        """Normalize Postgres URLs (including Supabase postgres://) to SQLAlchemy psycopg v3 driver."""
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def ensure_directories(self) -> None:
        Path(self.upload_dir).mkdir(parents=True, exist_ok=True)
        Path(self.reports_dir).mkdir(parents=True, exist_ok=True)
        (BACKEND_ROOT / "data").mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
