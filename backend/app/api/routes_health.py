"""Health and local AI (Ollama) status diagnostic routes."""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.schemas import OllamaStatusResponse
from app.services.llm_client import BaseLLMClient, get_llm_client

router = APIRouter(prefix="/api/health", tags=["Health & Local AI"])


@router.api_route("", methods=["GET", "HEAD"])
def health_check():
    """Basic backend liveness check."""
    return {
        "status": "ok",
        "app_name": settings.app_name,
        "tagline": settings.app_tagline,
        "privacy_mode": "100% local (no external APIs)",
    }


@router.api_route("/keepalive", methods=["GET", "HEAD"])
def keepalive(db: Session = Depends(get_db)):
    """Lightweight backend + database ping to prevent free-tier Render/Supabase sleep."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "db": "connected"}


@router.get("/ai", response_model=OllamaStatusResponse)
async def ai_status(
    model: Optional[str] = Query(default=None, description="Optional Ollama model tag to check"),
    llm_client: BaseLLMClient = Depends(get_llm_client),
):
    """Check whether local Ollama is running and which models are installed."""
    return await llm_client.check_status(preferred_model=model)
