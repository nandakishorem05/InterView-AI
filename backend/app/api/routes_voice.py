"""Optional local voice interview routes (free local STT via faster-whisper or browser APIs)."""

from pathlib import Path
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.voice_service import (
    VoiceTranscriptionError,
    get_voice_capabilities,
    transcribe_audio_bytes,
)

router = APIRouter(prefix="/api/voice", tags=["Optional Local Voice"])

MAX_AUDIO_BYTES = 25 * 1024 * 1024
ALLOWED_AUDIO_EXTS = {".webm", ".wav", ".ogg", ".mp3", ".m4a"}


@router.get("/capabilities")
def voice_capabilities():
    """Return available zero-cost local voice capabilities."""
    return get_voice_capabilities()


@router.post("/transcribe")
async def transcribe_voice_answer(file: UploadFile = File(...)):
    """Transcribe a recorded audio answer locally using faster-whisper if installed."""
    ext = Path(file.filename or "audio.webm").suffix.lower() or ".webm"
    if ext not in ALLOWED_AUDIO_EXTS:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "UNSUPPORTED_AUDIO_FORMAT",
                "message": f"Unsupported audio format '{ext}'.",
            },
        )
    audio_bytes = await file.read()
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=400,
            detail={"code": "AUDIO_TOO_LARGE", "message": "Audio clip exceeds 25 MB limit."},
        )

    try:
        transcript = transcribe_audio_bytes(audio_bytes, suffix=ext)
        return {"transcript": transcript, "engine": "faster-whisper"}
    except VoiceTranscriptionError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
