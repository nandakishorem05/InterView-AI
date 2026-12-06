"""Local Ollama LLM client with structured JSON validation, retry/repair, and availability diagnostics."""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import settings
from app.schemas import OllamaStatusResponse

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Base error for local LLM operations."""

    def __init__(self, code: str, message: str, recovery_steps: Optional[List[str]] = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.recovery_steps = recovery_steps or []


class OllamaUnavailableError(LLMError):
    """Raised when Ollama service cannot be reached."""


class ModelNotDownloadedError(LLMError):
    """Raised when the requested Ollama model is not installed locally."""


class LLMOutputError(LLMError):
    """Raised when model output fails JSON parsing or Pydantic validation after retries."""


RECOMMENDED_MODELS = [
    {
        "name": "qwen2.5:3b",
        "size": "~1.9 GB",
        "ram_required": "8 GB RAM",
        "notes": "Recommended default: fast, strong JSON instruction following on CPU/GPU.",
    },
    {
        "name": "llama3.2:3b",
        "size": "~2.0 GB",
        "ram_required": "8 GB RAM",
        "notes": "Lightweight conversational model with good English fluency.",
    },
    {
        "name": "qwen2.5:7b",
        "size": "~4.7 GB",
        "ram_required": "16 GB RAM",
        "notes": "Higher technical reasoning depth for 16+ GB RAM or 6+ GB VRAM systems.",
    },
    {
        "name": "llama3.1:8b",
        "size": "~4.9 GB",
        "ram_required": "16 GB RAM",
        "notes": "Strong all-round technical and behavioural interviewing capability.",
    },
]


def extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Robustly extract a JSON object from raw model output (even if wrapped in markdown)."""
    cleaned = raw_text.strip()
    # Strip markdown code fences if present
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Fallback: locate outermost braces
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = cleaned[start : end + 1]
        parsed = json.loads(candidate)
        if isinstance(parsed, dict):
            return parsed

    raise ValueError("No valid JSON object found in model output.")


class BaseLLMClient(ABC):
    """Abstract interface allowing Ollama in production and deterministic mocks in tests."""

    @abstractmethod
    async def check_status(self, preferred_model: Optional[str] = None) -> OllamaStatusResponse:
        """Check local AI service health and available models."""

    @abstractmethod
    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_model: Type[T],
        model_name: Optional[str] = None,
        temperature: float = 0.3,
        max_retries: int = 2,
    ) -> T:
        """Generate structured JSON validated against a Pydantic schema."""

    async def extract_text_from_image(self, image_bytes: bytes, mime_type: str = "image/png") -> str:
        """Optional vision fallback to transcribe text from an uploaded JD image."""
        return ""


class OllamaLLMClient(BaseLLMClient):
    """Zero-cost local LLM client communicating with Ollama's HTTP REST API."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        default_model: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ):
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.default_model = default_model or settings.ollama_model
        self.timeout_seconds = timeout_seconds or settings.ollama_timeout_seconds

    async def list_installed_models(self) -> List[str]:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{self.base_url}/api/tags")
            resp.raise_for_status()
            data = resp.json()
            return [m.get("name", "") for m in data.get("models", []) if m.get("name")]

    @staticmethod
    def _match_model(requested: str, installed: List[str]) -> Optional[str]:
        if requested in installed:
            return requested
        # Match e.g. "qwen2.5:3b" or "qwen2.5:latest"
        base = requested.split(":")[0]
        for m in installed:
            if m == requested or m.startswith(f"{requested}-") or m.split(":")[0] == base:
                return m
        return None

    async def check_status(self, preferred_model: Optional[str] = None) -> OllamaStatusResponse:
        requested_model = preferred_model or self.default_model
        try:
            installed = await self.list_installed_models()
        except (httpx.ConnectError, httpx.TimeoutException, httpx.HTTPError) as exc:
            return OllamaStatusResponse(
                ollama_reachable=False,
                base_url=self.base_url,
                configured_model=requested_model,
                active_model=None,
                model_available=False,
                installed_models=[],
                status_code="OLLAMA_NOT_RUNNING",
                message=(
                    f"Cannot connect to local Ollama server at {self.base_url}. "
                    "Make sure Ollama is installed and running."
                ),
                recovery_steps=[
                    "1. Install Ollama for Windows from https://ollama.com/download (free & open-source).",
                    "2. Open Command Prompt / PowerShell and run: ollama serve",
                    f"3. Download the recommended model: ollama pull {requested_model}",
                    "4. Click 'Re-check Local AI' in INTERVIEWMATE AI.",
                ],
                recommended_models=RECOMMENDED_MODELS,
            )

        matched = self._match_model(requested_model, installed)
        if matched:
            return OllamaStatusResponse(
                ollama_reachable=True,
                base_url=self.base_url,
                configured_model=requested_model,
                active_model=matched,
                model_available=True,
                installed_models=installed,
                status_code="READY",
                message=f"Local AI ready using Ollama model '{matched}'.",
                recovery_steps=[],
                recommended_models=RECOMMENDED_MODELS,
            )

        if installed:
            return OllamaStatusResponse(
                ollama_reachable=True,
                base_url=self.base_url,
                configured_model=requested_model,
                active_model=installed[0],
                model_available=False,
                installed_models=installed,
                status_code="MODEL_NOT_DOWNLOADED_FALLBACK_AVAILABLE",
                message=(
                    f"Configured model '{requested_model}' is not downloaded, "
                    f"but local model '{installed[0]}' is available."
                ),
                recovery_steps=[
                    f"Run: ollama pull {requested_model}",
                    f"Or select your installed model '{installed[0]}' in Interview Settings.",
                ],
                recommended_models=RECOMMENDED_MODELS,
            )

        return OllamaStatusResponse(
            ollama_reachable=True,
            base_url=self.base_url,
            configured_model=requested_model,
            active_model=None,
            model_available=False,
            installed_models=[],
            status_code="NO_MODELS_INSTALLED",
            message="Ollama is running, but no local models are downloaded yet.",
            recovery_steps=[
                f"Open PowerShell and run: ollama pull {requested_model}",
                "Wait for download (~1.9 GB) to finish, then click 'Re-check Local AI'.",
            ],
            recommended_models=RECOMMENDED_MODELS,
        )

    async def _resolve_model_or_raise(self, model_name: Optional[str]) -> str:
        requested = model_name or self.default_model
        try:
            installed = await self.list_installed_models()
        except (httpx.ConnectError, httpx.TimeoutException, httpx.HTTPError) as exc:
            raise OllamaUnavailableError(
                code="OLLAMA_NOT_RUNNING",
                message=(
                    f"Local AI service (Ollama) is not reachable at {self.base_url}. "
                    "Please start Ollama before running AI analysis or interviews."
                ),
                recovery_steps=[
                    "Install Ollama from https://ollama.com/download if not installed.",
                    "Start Ollama from the Start Menu or run `ollama serve` in PowerShell.",
                    f"Pull a model with `ollama pull {requested}`.",
                ],
            ) from exc

        matched = self._match_model(requested, installed)
        if matched:
            return matched

        if installed and model_name is None:
            # Automatically fall back to an installed local model if user didn't force an absent one
            logger.info("Configured model %s not found; using installed model %s", requested, installed[0])
            return installed[0]

        raise ModelNotDownloadedError(
            code="MODEL_NOT_DOWNLOADED",
            message=f"Ollama model '{requested}' is not downloaded locally.",
            recovery_steps=[
                f"Run in PowerShell: ollama pull {requested}",
                "Verify with: ollama list",
            ],
        )

    async def _chat_once(
        self,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
    ) -> str:
        ctx_candidates = [settings.ollama_num_ctx]
        if settings.ollama_num_ctx > 2048:
            ctx_candidates.append(2048)

        last_detail = ""
        for idx, ctx_size in enumerate(ctx_candidates):
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "stream": False,
                "format": "json",
                "options": {
                    "temperature": temperature,
                    "num_ctx": ctx_size,
                },
            }
            try:
                async with httpx.AsyncClient(timeout=float(self.timeout_seconds)) as client:
                    resp = await client.post(f"{self.base_url}/api/chat", json=payload)
                    if resp.status_code == 404:
                        raise ModelNotDownloadedError(
                            code="MODEL_NOT_DOWNLOADED",
                            message=f"Model '{model}' was not found by Ollama.",
                            recovery_steps=[f"Run: ollama pull {model}"],
                        )
                    if resp.status_code >= 500:
                        try:
                            err_json = resp.json()
                            last_detail = err_json.get("error") or resp.text
                        except Exception:
                            last_detail = resp.text or f"HTTP {resp.status_code}"
                        logger.warning(
                            "Ollama HTTP %s with num_ctx=%s: %s",
                            resp.status_code,
                            ctx_size,
                            last_detail[:300],
                        )
                        if idx < len(ctx_candidates) - 1:
                            continue
                        recovery = [
                            "Close heavy background apps/tabs to free RAM, or restart Ollama from the Windows system tray.",
                            "For 8 GB RAM systems, try a smaller model: `ollama pull qwen2.5:1.5b` (and select it in the top bar).",
                            f"Test the model directly in PowerShell: `ollama run {model} \"hi\"` to inspect Ollama's error.",
                        ]
                        raise LLMError(
                            code="OLLAMA_SERVER_ERROR",
                            message=f"Ollama failed to run '{model}': {last_detail}",
                            recovery_steps=recovery,
                        )
                    resp.raise_for_status()
                    data = resp.json()
                    return data.get("message", {}).get("content", "")
            except (ModelNotDownloadedError, LLMError):
                raise
            except (httpx.ConnectError, httpx.TimeoutException) as exc:
                raise OllamaUnavailableError(
                    code="OLLAMA_TIMEOUT_OR_CONNECTION",
                    message=f"Ollama connection failed or timed out after {self.timeout_seconds}s.",
                    recovery_steps=[
                        "Ensure Ollama is still running (`ollama serve`).",
                        "If the model is slow on CPU, switch to a smaller model like `qwen2.5:1.5b` or `qwen2.5:3b`.",
                    ],
                ) from exc
            except httpx.HTTPError as exc:
                raise LLMError(
                    code="OLLAMA_HTTP_ERROR",
                    message=f"Ollama returned an unexpected error: {exc}",
                    recovery_steps=["Check Ollama logs or restart Ollama."],
                ) from exc

        raise LLMError(
            code="OLLAMA_SERVER_ERROR",
            message=f"Ollama failed to run '{model}': {last_detail}",
            recovery_steps=["Restart Ollama or try `ollama pull qwen2.5:1.5b`."],
        )

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_model: Type[T],
        model_name: Optional[str] = None,
        temperature: float = 0.3,
        max_retries: int = 2,
    ) -> T:
        active_model = await self._resolve_model_or_raise(model_name)
        schema_hint = json.dumps(schema_model.model_json_schema(), indent=2)
        augmented_user = (
            f"{user_prompt}\n\n"
            f"Respond ONLY with a valid JSON object matching this JSON schema:\n{schema_hint}"
        )

        last_error: Optional[Exception] = None
        current_prompt = augmented_user

        for attempt in range(max_retries + 1):
            raw = await self._chat_once(active_model, system_prompt, current_prompt, temperature)
            try:
                parsed_dict = extract_json_object(raw)
                return schema_model.model_validate(parsed_dict)
            except (ValueError, json.JSONDecodeError, ValidationError) as exc:
                last_error = exc
                logger.warning(
                    "Invalid structured JSON on attempt %d/%d: %s",
                    attempt + 1,
                    max_retries + 1,
                    exc,
                )
                current_prompt = (
                    f"Your previous output could not be parsed/validated.\n"
                    f"Validation error: {exc}\n"
                    f"Previous output snippet:\n{raw[:1000]}\n\n"
                    f"Fix it and return ONLY a valid JSON object matching this schema:\n{schema_hint}"
                )

        raise LLMOutputError(
            code="INVALID_MODEL_JSON",
            message=(
                f"Local model '{active_model}' failed to produce valid structured JSON "
                f"after {max_retries + 1} attempts: {last_error}"
            ),
            recovery_steps=[
                "Try submitting again or switching to `qwen2.5:3b` / `qwen2.5:7b` for stronger JSON compliance."
            ],
        )


class OpenAICompatibleLLMClient(BaseLLMClient):
    """Optional OpenAI-compatible client (e.g., Groq free tier) for cloud portfolio hosting."""

    def __init__(
        self,
        api_base: Optional[str] = None,
        api_key: Optional[str] = None,
        default_model: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ):
        self.api_base = (api_base or settings.llm_api_base).rstrip("/")
        self.api_key = api_key if api_key is not None else settings.llm_api_key
        self.default_model = default_model or settings.llm_model
        self.timeout_seconds = timeout_seconds or settings.ollama_timeout_seconds

    PREFERRED_CLOUD_MODELS = [
        "llama-3.1-8b-instant",
        "llama-3.3-70b-versatile",
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "qwen/qwen3-32b",
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-20b",
    ]

    async def list_available_models(self) -> List[str]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{self.api_base}/models", headers=headers)
            if resp.status_code in {401, 403}:
                raise LLMError(
                    code="INVALID_API_KEY",
                    message=f"Cloud LLM rejected LLM_API_KEY (HTTP {resp.status_code}).",
                    recovery_steps=["Verify LLM_API_KEY in Render Environment Variables."],
                )
            resp.raise_for_status()
            raw_models = resp.json().get("data", [])
            chat_models = []
            for item in raw_models:
                mid = str(item.get("id", "")).strip()
                lower = mid.lower()
                if not mid:
                    continue
                if any(skip in lower for skip in ("whisper", "prompt-guard", "guard", "tts", "safeguard")):
                    continue
                chat_models.append(mid)
            return chat_models

    def _pick_working_model(self, requested: str, available: List[str]) -> str:
        if requested in available:
            return requested
        for pref in self.PREFERRED_CLOUD_MODELS:
            if pref in available:
                return pref
        return available[0] if available else requested

    async def check_status(self, preferred_model: Optional[str] = None) -> OllamaStatusResponse:
        model = (preferred_model or self.default_model).strip()
        if not self.api_key.strip():
            return OllamaStatusResponse(
                ollama_reachable=False,
                base_url=self.api_base,
                configured_model=model,
                active_model=None,
                model_available=False,
                installed_models=[],
                status_code="API_KEY_MISSING",
                message="Cloud LLM_PROVIDER is enabled, but LLM_API_KEY is not set.",
                recovery_steps=[
                    "Create a free API key at https://console.groq.com (no credit card required).",
                    "Set LLM_API_KEY in your Render environment variables.",
                ],
                recommended_models=[],
            )
        try:
            available = await self.list_available_models()
        except LLMError as exc:
            return OllamaStatusResponse(
                ollama_reachable=False,
                base_url=self.api_base,
                configured_model=model,
                active_model=None,
                model_available=False,
                installed_models=[],
                status_code=exc.code,
                message=exc.message,
                recovery_steps=exc.recovery_steps,
                recommended_models=[],
            )
        except Exception:
            available = [model]

        active = self._pick_working_model(model, available)
        return OllamaStatusResponse(
            ollama_reachable=True,
            base_url=self.api_base,
            configured_model=model,
            active_model=active,
            model_available=active == model,
            installed_models=available or [active],
            status_code="READY",
            message=f"Cloud AI ready using '{active}'.",
            recovery_steps=[],
            recommended_models=[],
        )

    async def _chat_once(
        self,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
    ) -> str:
        if not self.api_key.strip():
            raise OllamaUnavailableError(
                code="API_KEY_MISSING",
                message="LLM_API_KEY is missing for cloud inference.",
                recovery_steps=["Set LLM_API_KEY in your backend environment variables."],
            )
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            available = await self.list_available_models()
        except LLMError:
            raise
        except Exception:
            available = []

        # Build candidate fallback chain so 429 rate-limits or 404 model_not_found rotate seamlessly
        candidates: List[str] = [model]
        for fallback in self.PREFERRED_CLOUD_MODELS + available:
            if fallback and fallback not in candidates and (not available or fallback in available):
                candidates.append(fallback)
        # Keep fallback attempts bounded
        candidates = candidates[:4]

        last_err_msg = ""
        for idx, cand_model in enumerate(candidates):
            payload: Dict[str, Any] = {
                "model": cand_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
                "max_tokens": 2500,
                "response_format": {"type": "json_object"},
            }
            try:
                async with httpx.AsyncClient(timeout=float(self.timeout_seconds)) as client:
                    resp = await client.post(
                        f"{self.api_base}/chat/completions", json=payload, headers=headers
                    )
                    if resp.status_code == 400 and any(
                        kw in resp.text
                        for kw in (
                            "response_format",
                            "json_validate_failed",
                            "failed_generation",
                            "max completion tokens",
                        )
                    ):
                        payload.pop("response_format", None)
                        payload["max_tokens"] = 3200
                        resp = await client.post(
                            f"{self.api_base}/chat/completions", json=payload, headers=headers
                        )

                    if resp.status_code in {400, 404, 413, 429}:
                        last_err_msg = f"HTTP {resp.status_code} ({cand_model}): {resp.text[:250]}"
                        logger.warning("Cloud LLM rotating away from %s: %s", cand_model, last_err_msg)
                        if idx < len(candidates) - 1:
                            continue
                        if resp.status_code == 429:
                            retry_after = resp.headers.get("retry-after", "3")
                            try:
                                wait_s = min(6.0, max(1.5, float(retry_after)))
                            except ValueError:
                                wait_s = 3.0
                            await asyncio.sleep(wait_s)
                            retry_resp = await client.post(
                                f"{self.api_base}/chat/completions", json=payload, headers=headers
                            )
                            if retry_resp.status_code < 400:
                                return retry_resp.json()["choices"][0]["message"]["content"]
                        raise LLMError(
                            code="CLOUD_LLM_RATE_LIMIT" if resp.status_code == 429 else "CLOUD_LLM_HTTP_ERROR",
                            message=(
                                "Free cloud AI rate limit reached temporarily. Wait a few seconds and submit again."
                                if resp.status_code == 429
                                else f"Cloud LLM {last_err_msg}"
                            ),
                            recovery_steps=[
                                "Wait 5-10 seconds and click Submit again (Groq free tier resets every minute).",
                                "Or select another model from the top-bar dropdown.",
                            ],
                        )

                    if resp.status_code >= 400:
                        raise LLMError(
                            code="CLOUD_LLM_HTTP_ERROR",
                            message=f"Cloud LLM HTTP {resp.status_code}: {resp.text[:300]}",
                            recovery_steps=["Verify LLM_API_KEY, LLM_MODEL, and rate limits."],
                        )
                    data = resp.json()
                    return data["choices"][0]["message"]["content"]
            except LLMError:
                raise
            except (httpx.ConnectError, httpx.TimeoutException) as exc:
                raise OllamaUnavailableError(
                    code="CLOUD_LLM_UNREACHABLE",
                    message=f"Failed to reach cloud LLM endpoint {self.api_base}: {exc}",
                    recovery_steps=["Check internet connectivity and LLM_API_BASE."],
                ) from exc

        raise LLMError(
            code="CLOUD_LLM_HTTP_ERROR",
            message=f"Cloud LLM failed across fallback models: {last_err_msg}",
            recovery_steps=["Wait a few seconds and retry."],
        )

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_model: Type[T],
        model_name: Optional[str] = None,
        temperature: float = 0.3,
        max_retries: int = 2,
    ) -> T:
        requested = (model_name or self.default_model).strip()
        active_model = requested
        try:
            available = await self.list_available_models()
            if available and requested not in available:
                active_model = self._pick_working_model(requested, available)
                logger.info("Cloud model %s unavailable; auto-selected %s", requested, active_model)
        except LLMError:
            raise
        except Exception:
            pass

        # Compact JSON schema cuts ~40% of prompt tokens on Groq free tier
        schema_hint = json.dumps(schema_model.model_json_schema(), separators=(",", ":"))
        current_prompt = (
            f"{user_prompt}\n\n"
            f"Respond ONLY with a valid JSON object matching this JSON schema:\n{schema_hint}"
        )
        last_error: Optional[Exception] = None
        for attempt in range(max_retries + 1):
            raw = await self._chat_once(active_model, system_prompt, current_prompt, temperature)
            try:
                parsed_dict = extract_json_object(raw)
                return schema_model.model_validate(parsed_dict)
            except (ValueError, json.JSONDecodeError, ValidationError) as exc:
                last_error = exc
                logger.warning("Cloud JSON invalid on attempt %d: %s", attempt + 1, exc)
                current_prompt = (
                    f"Previous output failed validation: {exc}\n"
                    f"Previous snippet:\n{raw[:1000]}\n\n"
                    f"Return ONLY a valid JSON object matching this schema:\n{schema_hint}"
                )
        raise LLMOutputError(
            code="INVALID_MODEL_JSON",
            message=f"Model '{active_model}' failed structured JSON validation: {last_error}",
        )

    async def extract_text_from_image(self, image_bytes: bytes, mime_type: str = "image/png") -> str:
        """Use a vision-capable Groq/OpenAI-compatible model to transcribe a JD screenshot."""
        if not self.api_key.strip():
            return ""
        b64 = base64.b64encode(image_bytes).decode("ascii")
        data_uri = f"data:{mime_type};base64,{b64}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        vision_candidates = [
            "meta-llama/llama-4-scout-17b-16e-instruct",
            "qwen/qwen3.8-27b",
            self.default_model,
        ]
        try:
            available = await self.list_available_models()
            if available:
                filtered = [m for m in vision_candidates if m in available]
                if filtered:
                    vision_candidates = filtered
        except Exception:
            pass

        for v_model in vision_candidates:
            payload = {
                "model": v_model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Transcribe ALL text from this job description image accurately in plain text. Return only the extracted text.",
                            },
                            {"type": "image_url", "image_url": {"url": data_uri}},
                        ],
                    }
                ],
                "temperature": 0.1,
                "max_tokens": 1200,
            }
            try:
                async with httpx.AsyncClient(timeout=float(self.timeout_seconds)) as client:
                    resp = await client.post(
                        f"{self.api_base}/chat/completions", json=payload, headers=headers
                    )
                    if resp.status_code < 400:
                        txt = resp.json()["choices"][0]["message"]["content"]
                        if txt and txt.strip():
                            return txt.strip()
            except Exception as exc:
                logger.warning("Vision JD extraction failed on %s: %s", v_model, exc)
        return ""


_default_ollama_client = OllamaLLMClient()


def get_llm_client() -> BaseLLMClient:
    """FastAPI dependency returning local Ollama (default) or configured OpenAI-compatible client."""
    provider = settings.llm_provider.strip().lower()
    if provider in {"groq", "openai_compatible", "cloud"}:
        return OpenAICompatibleLLMClient(
            api_base=settings.llm_api_base,
            api_key=settings.llm_api_key,
            default_model=settings.llm_model,
            timeout_seconds=settings.ollama_timeout_seconds,
        )
    return _default_ollama_client
