"""Optional 100% free local voice support (faster-whisper STT & browser SpeechSynthesis)."""

from __future__ import annotations

import importlib.util
import tempfile
from pathlib import Path
from typing import Any, Dict

from app.config import settings


class VoiceTranscriptionError(Exception):
    """Raised when optional backend speech transcription is unavailable or fails."""

    def __init__(self, code: str, message: str, status_code: int = 501):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


_whisper_model_instance = None


def is_faster_whisper_installed() -> bool:
    return importlib.util.find_spec("faster_whisper") is not None


def get_voice_capabilities() -> Dict[str, Any]:
    """Report which local voice technologies are available without paid cloud APIs."""
    fw_installed = is_faster_whisper_installed()
    return {
        "voice_mode_supported": True,
        "text_mode_always_available": True,
        "browser_tts_supported": True,
        "browser_stt_supported": True,
        "backend_whisper_installed": fw_installed,
        "whisper_model_size": settings.whisper_model_size if fw_installed else None,
        "notes": (
            "Browser Web Speech API (SpeechSynthesis + SpeechRecognition) and MediaRecorder work "
            "out of the box for free in Microsoft Edge and Google Chrome on Windows 11. "
            + (
                f"Local offline faster-whisper ({settings.whisper_model_size}) is also installed."
                if fw_installed
                else "Install optional `faster-whisper` (`pip install faster-whisper`) for offline Whisper STT."
            )
        ),
    }


def transcribe_audio_bytes(audio_bytes: bytes, suffix: str = ".webm") -> str:
    """Transcribe recorded microphone audio locally using faster-whisper if installed."""
    global _whisper_model_instance
    if not is_faster_whisper_installed():
        raise VoiceTranscriptionError(
            code="FASTER_WHISPER_NOT_INSTALLED",
            message=(
                "Optional backend STT (`faster-whisper`) is not installed. "
                "Use the built-in browser live transcription or type/edit your answer directly."
            ),
            status_code=501,
        )

    if not audio_bytes:
        raise VoiceTranscriptionError(
            code="EMPTY_AUDIO",
            message="Recorded audio payload was empty.",
            status_code=400,
        )

    try:
        from faster_whisper import WhisperModel  # type: ignore

        if _whisper_model_instance is None:
            _whisper_model_instance = WhisperModel(
                settings.whisper_model_size,
                device=settings.whisper_device,
                compute_type="int8",
            )

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(audio_bytes)
            tmp_path = Path(tmp.name)

        try:
            segments, _ = _whisper_model_instance.transcribe(str(tmp_path), beam_size=1)
            transcript = " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()
            return transcript
        finally:
            tmp_path.unlink(missing_ok=True)
    except Exception as exc:
        raise VoiceTranscriptionError(
            code="TRANSCRIPTION_FAILED",
            message=f"Local Whisper transcription failed: {exc}",
            status_code=500,
        ) from exc
