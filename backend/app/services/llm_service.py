import asyncio
import base64
import logging
import re
import time
from typing import Any, Callable, Optional

import httpx
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.prompts.instagram import build_instagram_prompt
from app.prompts.linkedin import build_linkedin_prompt
from app.prompts.x import build_x_prompt
from app.schemas.caption import (
    PersonalizationSettings,
    PlatformCaptionsResponse,
    PlatformEnum,
    PlatformResult,
)
from app.services.video_service import (
    FFmpegUnavailableError,
    VideoFrame,
    VideoMetadata,
    VideoValidationError,
    extract_representative_frames,
)

logger = logging.getLogger(__name__)

PROMPT_BUILDERS: dict[PlatformEnum, Callable[..., str]] = {
    PlatformEnum.instagram: build_instagram_prompt,
    PlatformEnum.linkedin: build_linkedin_prompt,
    PlatformEnum.x: build_x_prompt,
}

# Verified multimodal (text + image) models on OpenRouter
KNOWN_VISION_MODELS = {
    "nvidia/nemotron-3.5-super-vl:free",
    "google/gemma-4-26b-a4b-it:free",
}


class LLMServiceError(Exception):
    """Raised when the LLM service encounters a configuration or fatal error."""


def _is_free_model(model_id: str) -> bool:
    """Check if an OpenRouter model identifier is a free-tier endpoint."""
    return model_id.strip().lower().endswith(":free")


def _supports_vision(model_id: str) -> bool:
    """Verify whether a configured model supports image input modality."""
    normalized = model_id.strip().lower()
    if normalized in KNOWN_VISION_MODELS:
        return True
    vision_markers = ("-vl", "vision", "gemma-4", "gpt-4o", "gemini-", "claude-3", "claude-4")
    return any(marker in normalized for marker in vision_markers)


def _captions_json_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "platform": {
                "type": "string",
                "enum": ["instagram", "linkedin", "x"],
            },
            "captions": {
                "type": "array",
                "minItems": 3,
                "maxItems": 3,
                "items": {
                    "type": "object",
                    "properties": {
                        "caption": {"type": "string"},
                        "hashtags": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                    },
                    "required": ["caption", "hashtags"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["platform", "captions"],
        "additionalProperties": False,
    }


def _build_response_format() -> dict[str, Any]:
    """Build strict JSON Schema response_format for OpenRouter Chat Completions."""
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "platform_captions_response",
            "strict": True,
            "schema": _captions_json_schema(),
        },
    }


def _extract_json_text(raw_text: str) -> str:
    """Strip optional markdown code fences before JSON parsing."""
    cleaned = raw_text.strip()
    fence_match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```$", cleaned, re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def _extract_responses_api_text(payload: dict[str, Any]) -> str:
    """Extract text output from OpenRouter Responses API JSON payload."""
    if isinstance(payload.get("output_text"), str) and payload["output_text"].strip():
        return payload["output_text"]
    for item in payload.get("output") or []:
        if item.get("type") == "message":
            for part in item.get("content") or []:
                if part.get("type") in ("output_text", "text") and part.get("text"):
                    return part["text"]
    raise ValueError("Empty output returned from OpenRouter Responses API.")


class OpenRouterCaptionService:
    """Modular service for generating platform-specific captions via OpenRouter."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        client: Optional[Any] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._client = client

    def _get_client(self) -> OpenAI:
        if self._client is not None:
            return self._client
        if self.settings.LLM_PROVIDER.lower() != "openrouter":
            raise LLMServiceError(
                f"Unsupported LLM_PROVIDER '{self.settings.LLM_PROVIDER}'. Expected 'openrouter'."
            )
        if not self.settings.OPENROUTER_API_KEY:
            raise LLMServiceError("OPENROUTER_API_KEY is not configured on the server.")
        self._client = OpenAI(
            base_url=self.settings.OPENROUTER_BASE_URL,
            api_key=self.settings.OPENROUTER_API_KEY,
            timeout=self.settings.LLM_TIMEOUT_SECONDS,
            default_headers={
                "X-Title": "Social Media Caption Generator",
            },
        )
        return self._client

    def _build_messages(
        self,
        platform: PlatformEnum,
        description: Optional[str],
        image_bytes: Optional[bytes] = None,
        image_mime_type: Optional[str] = None,
        personalization: Optional[PersonalizationSettings] = None,
        video_frames: Optional[list[VideoFrame]] = None,
    ) -> list[dict[str, Any]]:
        if video_frames:
            timestamps = [f.timestamp_label for f in video_frames]
            prompt_text = PROMPT_BUILDERS[platform](
                description=description,
                has_image=True,
                media_type="video",
                personalization=personalization,
                video_frame_timestamps=timestamps,
            )
            content: list[dict[str, Any]] = [{"type": "text", "text": prompt_text}]
            for frame in video_frames:
                b64_frame = base64.b64encode(frame.image_bytes).decode("utf-8")
                content.append({"type": "text", "text": f"[Video frame at {frame.timestamp_label}]"})
                content.append(
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{frame.mime_type};base64,{b64_frame}"},
                    }
                )
            return [{"role": "user", "content": content}]

        has_image = image_bytes is not None
        prompt_text = PROMPT_BUILDERS[platform](
            description=description,
            has_image=has_image,
            media_type="image" if has_image else "none",
            personalization=personalization,
        )

        content = [{"type": "text", "text": prompt_text}]
        if image_bytes is not None and image_mime_type is not None:
            b64_image = base64.b64encode(image_bytes).decode("utf-8")
            content.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{image_mime_type};base64,{b64_image}",
                    },
                }
            )

        return [{"role": "user", "content": content}]

    def _extract_usage_metadata(self, response: Any) -> dict[str, Any]:
        """Extract actual OpenRouter token counts, cost, provider, and generation ID."""
        generation_id = getattr(response, "id", None)
        provider = getattr(response, "provider", None)
        if not provider and hasattr(response, "model_extra") and isinstance(response.model_extra, dict):
            provider = response.model_extra.get("provider")

        usage = getattr(response, "usage", None)
        prompt_tokens = None
        completion_tokens = None
        total_tokens = None
        cost_usd = None
        cost_is_actual = False

        if usage is not None:
            prompt_tokens = getattr(usage, "prompt_tokens", None)
            completion_tokens = getattr(usage, "completion_tokens", None)
            total_tokens = getattr(usage, "total_tokens", None)
            raw_cost = getattr(usage, "cost", None)
            if raw_cost is None and hasattr(usage, "model_extra") and isinstance(usage.model_extra, dict):
                raw_cost = usage.model_extra.get("cost")
            if raw_cost is None and isinstance(usage, dict):
                prompt_tokens = usage.get("prompt_tokens")
                completion_tokens = usage.get("completion_tokens")
                total_tokens = usage.get("total_tokens")
                raw_cost = usage.get("cost")
            if raw_cost is not None:
                try:
                    cost_usd = float(raw_cost)
                    cost_is_actual = True
                except (TypeError, ValueError):
                    cost_usd = None

        return {
            "generation_id": str(generation_id) if generation_id else None,
            "provider": str(provider) if provider else "openrouter",
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "cost_usd": cost_usd,
            "cost_is_actual": cost_is_actual,
        }

    def _call_openrouter_sync(
        self,
        model: str,
        messages: list[dict[str, Any]],
    ) -> tuple[PlatformCaptionsResponse, dict[str, Any]]:
        client = self._get_client()
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format=_build_response_format(),
            temperature=0.75,
            extra_body={"usage": {"include": True}},
        )

        choices = getattr(response, "choices", None) or []
        if not choices:
            raise ValueError("Empty choices returned from OpenRouter.")

        raw_content = getattr(choices[0].message, "content", None)
        if not raw_content:
            raise ValueError("Empty message content returned from OpenRouter.")

        json_text = _extract_json_text(raw_content)
        validated = PlatformCaptionsResponse.model_validate_json(json_text)
        usage_meta = self._extract_usage_metadata(response)
        return validated, usage_meta

    def _call_openrouter_native_video_sync(
        self,
        model: str,
        platform: PlatformEnum,
        description: Optional[str],
        video_bytes: bytes,
        video_mime_type: str,
        personalization: Optional[PersonalizationSettings],
    ) -> PlatformCaptionsResponse:
        """Attempt Approach 1: OpenRouter Responses API with input_video."""
        if not self.settings.OPENROUTER_API_KEY:
            raise LLMServiceError("OPENROUTER_API_KEY is not configured on the server.")

        prompt_text = PROMPT_BUILDERS[platform](
            description=description,
            has_image=False,
            media_type="video",
            personalization=personalization,
        )
        b64_video = base64.b64encode(video_bytes).decode("utf-8")
        payload = {
            "model": model,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_video",
                            "video_url": f"data:{video_mime_type};base64,{b64_video}",
                        },
                        {"type": "input_text", "text": prompt_text},
                    ],
                }
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "platform_captions_response",
                    "strict": True,
                    "schema": _captions_json_schema(),
                }
            },
        }

        resp = httpx.post(
            f"{self.settings.OPENROUTER_BASE_URL.rstrip('/')}/responses",
            headers={
                "Authorization": f"Bearer {self.settings.OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "X-Title": "Social Media Caption Generator",
            },
            json=payload,
            timeout=self.settings.LLM_TIMEOUT_SECONDS,
        )
        if resp.status_code >= 400:
            raise RuntimeError(
                f"Native video endpoint returned HTTP {resp.status_code}: {resp.text[:200]}"
            )

        raw_text = _extract_responses_api_text(resp.json())
        json_text = _extract_json_text(raw_text)
        return PlatformCaptionsResponse.model_validate_json(json_text)

    def _get_candidate_models(self, has_media: bool) -> list[str]:
        """Return primary model and, if valid for modality & cost policy, backup model."""
        candidates = [self.settings.OPENROUTER_MODEL]
        backup = (self.settings.BACKUP_MODEL or "").strip()
        if backup and backup != self.settings.OPENROUTER_MODEL:
            if not self.settings.ALLOW_PAID_FALLBACK and not _is_free_model(backup):
                logger.warning(
                    "Skipping backup model '%s' because ALLOW_PAID_FALLBACK is false.",
                    backup,
                )
            elif has_media and not _supports_vision(backup):
                logger.warning(
                    "Skipping backup model '%s' for media request because it is not vision-capable.",
                    backup,
                )
            else:
                candidates.append(backup)
        return candidates

    async def _run_chat_with_retries(
        self,
        platform: PlatformEnum,
        messages: list[dict[str, Any]],
        has_media: bool,
    ) -> PlatformResult:
        candidate_models = self._get_candidate_models(has_media=has_media)
        max_attempts_per_model = max(1, 1 + self.settings.LLM_MAX_RETRIES)
        last_error_msg = "Failed to generate captions."
        attempts_log: list[dict[str, Any]] = []

        for model_idx, model_name in enumerate(candidate_models):
            is_fallback = model_idx > 0
            if is_fallback:
                logger.info(
                    "Switching to backup model '%s' for platform=%s",
                    model_name,
                    platform.value,
                )

            for attempt in range(1, max_attempts_per_model + 1):
                call_start = time.monotonic()
                try:
                    validated, usage_meta = await asyncio.wait_for(
                        asyncio.to_thread(self._call_openrouter_sync, model_name, messages),
                        timeout=self.settings.LLM_TIMEOUT_SECONDS,
                    )
                    latency_ms = int((time.monotonic() - call_start) * 1000)
                    attempts_log.append(
                        {
                            "platform": platform.value,
                            "model_name": model_name,
                            "latency_ms": latency_ms,
                            "status": "success",
                            "fallback_used": is_fallback,
                            "error_category": None,
                            **usage_meta,
                        }
                    )
                    return PlatformResult(
                        platform=platform,
                        status="success",
                        captions=validated.captions,
                        error=None,
                        model_used=model_name,
                        attempts=attempts_log,
                    )
                except (asyncio.TimeoutError, APITimeoutError):
                    latency_ms = int((time.monotonic() - call_start) * 1000)
                    attempts_log.append(
                        {
                            "platform": platform.value,
                            "model_name": model_name,
                            "provider": "openrouter",
                            "latency_ms": latency_ms,
                            "status": "failed",
                            "fallback_used": is_fallback,
                            "error_category": "timeout",
                        }
                    )
                    logger.warning(
                        "OpenRouter timed out for model=%s platform=%s (attempt %d/%d)",
                        model_name,
                        platform.value,
                        attempt,
                        max_attempts_per_model,
                    )
                    last_error_msg = "AI generation timed out. Please try again."
                    if attempt < max_attempts_per_model:
                        await asyncio.sleep(min(0.5 * (2 ** (attempt - 1)), 4.0))
                except LLMServiceError as exc:
                    return PlatformResult(
                        platform=platform,
                        status="failed",
                        captions=[],
                        error=str(exc),
                        attempts=attempts_log,
                    )
                except AuthenticationError:
                    attempts_log.append(
                        {
                            "platform": platform.value,
                            "model_name": model_name,
                            "provider": "openrouter",
                            "latency_ms": int((time.monotonic() - call_start) * 1000),
                            "status": "failed",
                            "fallback_used": is_fallback,
                            "error_category": "auth_error",
                        }
                    )
                    logger.error("OpenRouter authentication failed.")
                    return PlatformResult(
                        platform=platform,
                        status="failed",
                        captions=[],
                        error="AI service authentication failed. Please check server configuration.",
                        attempts=attempts_log,
                    )
                except RateLimitError:
                    attempts_log.append(
                        {
                            "platform": platform.value,
                            "model_name": model_name,
                            "provider": "openrouter",
                            "latency_ms": int((time.monotonic() - call_start) * 1000),
                            "status": "failed",
                            "fallback_used": is_fallback,
                            "error_category": "rate_limit",
                        }
                    )
                    logger.warning(
                        "OpenRouter rate limit reached for model=%s platform=%s",
                        model_name,
                        platform.value,
                    )
                    last_error_msg = "AI rate limit reached. Please wait a moment and try again."
                    break
                except APIStatusError as exc:
                    status_code = getattr(exc, "status_code", None)
                    attempts_log.append(
                        {
                            "platform": platform.value,
                            "model_name": model_name,
                            "provider": "openrouter",
                            "latency_ms": int((time.monotonic() - call_start) * 1000),
                            "status": "failed",
                            "fallback_used": is_fallback,
                            "error_category": f"api_status_{status_code}",
                        }
                    )
                    logger.warning(
                        "OpenRouter API error for model=%s platform=%s status=%s (attempt %d/%d)",
                        model_name,
                        platform.value,
                        status_code,
                        attempt,
                        max_attempts_per_model,
                    )
                    last_error_msg = "AI service returned an error while generating captions."
                    if status_code in (400, 404):
                        break
                except APIConnectionError:
                    attempts_log.append(
                        {
                            "platform": platform.value,
                            "model_name": model_name,
                            "provider": "openrouter",
                            "latency_ms": int((time.monotonic() - call_start) * 1000),
                            "status": "failed",
                            "fallback_used": is_fallback,
                            "error_category": "connection_error",
                        }
                    )
                    logger.warning(
                        "OpenRouter connection error for model=%s platform=%s (attempt %d/%d)",
                        model_name,
                        platform.value,
                        attempt,
                        max_attempts_per_model,
                    )
                    last_error_msg = "Unable to connect to the AI service. Please try again."
                except (ValidationError, ValueError) as exc:
                    attempts_log.append(
                        {
                            "platform": platform.value,
                            "model_name": model_name,
                            "provider": "openrouter",
                            "latency_ms": int((time.monotonic() - call_start) * 1000),
                            "status": "failed",
                            "fallback_used": is_fallback,
                            "error_category": "malformed_response",
                        }
                    )
                    logger.warning(
                        "Malformed AI response from model=%s platform=%s (attempt %d/%d): %s",
                        model_name,
                        platform.value,
                        attempt,
                        max_attempts_per_model,
                        type(exc).__name__,
                    )
                    last_error_msg = "AI returned an invalid response format. Please try again."
                except Exception as exc:
                    attempts_log.append(
                        {
                            "platform": platform.value,
                            "model_name": model_name,
                            "provider": "openrouter",
                            "latency_ms": int((time.monotonic() - call_start) * 1000),
                            "status": "failed",
                            "fallback_used": is_fallback,
                            "error_category": type(exc).__name__,
                        }
                    )
                    logger.exception(
                        "Unexpected error generating captions for model=%s platform=%s: %s",
                        model_name,
                        platform.value,
                        type(exc).__name__,
                    )
                    last_error_msg = "An unexpected error occurred during caption generation."
                    break

        return PlatformResult(
            platform=platform,
            status="failed",
            captions=[],
            error=last_error_msg,
            attempts=attempts_log,
        )

    async def generate_platform_captions(
        self,
        platform: PlatformEnum,
        description: Optional[str],
        image_bytes: Optional[bytes] = None,
        image_mime_type: Optional[str] = None,
        personalization: Optional[PersonalizationSettings] = None,
        video_frames: Optional[list[VideoFrame]] = None,
    ) -> PlatformResult:
        """Generate and validate 3 unique captions for a single platform."""
        has_media = image_bytes is not None or bool(video_frames)
        messages = self._build_messages(
            platform=platform,
            description=description,
            image_bytes=image_bytes,
            image_mime_type=image_mime_type,
            personalization=personalization,
            video_frames=video_frames,
        )
        return await self._run_chat_with_retries(
            platform=platform,
            messages=messages,
            has_media=has_media,
        )

    async def generate_all_platforms(
        self,
        platforms: list[PlatformEnum],
        description: Optional[str],
        image_bytes: Optional[bytes] = None,
        image_mime_type: Optional[str] = None,
        personalization: Optional[PersonalizationSettings] = None,
    ) -> dict[str, PlatformResult]:
        """Generate captions for all selected platforms (text or image)."""
        tasks = [
            self.generate_platform_captions(
                platform=platform,
                description=description,
                image_bytes=image_bytes,
                image_mime_type=image_mime_type,
                personalization=personalization,
            )
            for platform in platforms
        ]
        results_list = await asyncio.gather(*tasks)
        return {res.platform.value: res for res in results_list}

    async def generate_for_video(
        self,
        platforms: list[PlatformEnum],
        description: Optional[str],
        video_bytes: bytes,
        video_metadata: VideoMetadata,
        personalization: Optional[PersonalizationSettings] = None,
    ) -> tuple[dict[str, PlatformResult], str]:
        """
        Generate captions for a video using Approach 1 (Native Video API) first,
        automatically falling back to Approach 2 (FFmpeg Frame Extraction) if native fails.
        Returns (results_dict, video_processing_mode).
        """
        results: dict[str, PlatformResult] = {}
        native_failed_for_first = False

        # Approach 1: Try native video understanding on the first platform
        first_platform = platforms[0]
        try:
            validated = await asyncio.wait_for(
                asyncio.to_thread(
                    self._call_openrouter_native_video_sync,
                    self.settings.OPENROUTER_MODEL,
                    first_platform,
                    description,
                    video_bytes,
                    video_metadata.mime_type,
                    personalization,
                ),
                timeout=self.settings.LLM_TIMEOUT_SECONDS,
            )
            results[first_platform.value] = PlatformResult(
                platform=first_platform,
                status="success",
                captions=validated.captions,
                error=None,
            )
        except Exception as exc:
            logger.info(
                "Native video understanding unavailable (%s); falling back to FFmpeg frame extraction.",
                str(exc)[:150],
            )
            native_failed_for_first = True

        if not native_failed_for_first:
            # Native video succeeded for first platform; process remaining sequentially to protect free quotas
            for platform in platforms[1:]:
                try:
                    validated = await asyncio.wait_for(
                        asyncio.to_thread(
                            self._call_openrouter_native_video_sync,
                            self.settings.OPENROUTER_MODEL,
                            platform,
                            description,
                            video_bytes,
                            video_metadata.mime_type,
                            personalization,
                        ),
                        timeout=self.settings.LLM_TIMEOUT_SECONDS,
                    )
                    results[platform.value] = PlatformResult(
                        platform=platform,
                        status="success",
                        captions=validated.captions,
                        error=None,
                    )
                except Exception as exc:
                    results[platform.value] = PlatformResult(
                        platform=platform,
                        status="failed",
                        captions=[],
                        error=f"Video generation failed: {type(exc).__name__}",
                    )
            return results, "native"

        # Approach 2: FFmpeg representative frame extraction fallback
        try:
            frames = await asyncio.to_thread(
                extract_representative_frames,
                video_bytes,
                video_metadata,
                self.settings.VIDEO_FALLBACK_MAX_FRAMES,
            )
        except FFmpegUnavailableError as exc:
            for platform in platforms:
                results[platform.value] = PlatformResult(
                    platform=platform,
                    status="failed",
                    captions=[],
                    error=str(exc),
                )
            return results, "ffmpeg_frames"
        except VideoValidationError as exc:
            for platform in platforms:
                results[platform.value] = PlatformResult(
                    platform=platform,
                    status="failed",
                    captions=[],
                    error=exc.message,
                )
            return results, "ffmpeg_frames"

        # Process platforms sequentially with extracted frames to avoid exhausting free quotas
        for platform in platforms:
            results[platform.value] = await self.generate_platform_captions(
                platform=platform,
                description=description,
                personalization=personalization,
                video_frames=frames,
            )

        return results, "ffmpeg_frames"


LLMService = OpenRouterCaptionService
