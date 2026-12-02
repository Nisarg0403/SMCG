import asyncio
import io
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
import pytest
from openai import RateLimitError
from PIL import Image

from app.core.config import Settings
from app.schemas.caption import PlatformCaptionsResponse, PlatformEnum
from app.services.image_service import validate_and_process_image
from app.services.llm_service import OpenRouterCaptionService
from app.services.supabase_service import SupabaseService, SupabaseServiceError


def _make_chat_completion(content: str) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )


def test_image_service_resizes_large_image():
    buf = io.BytesIO()
    Image.new("RGBA", (3000, 1500), color=(255, 0, 0, 255)).save(buf, format="PNG")
    processed_bytes, mime = validate_and_process_image(
        raw_bytes=buf.getvalue(),
        filename="big.png",
        content_type="image/png",
        max_size_bytes=10 * 1024 * 1024,
    )
    assert mime == "image/png"
    with Image.open(io.BytesIO(processed_bytes)) as out_img:
        assert max(out_img.size) == 2048


def test_llm_service_retries_malformed_response_and_succeeds():
    valid_json = PlatformCaptionsResponse(
        platform=PlatformEnum.instagram,
        captions=[
            {"caption": "First unique caption.", "hashtags": ["travel", "#sun"]},
            {"caption": "Second unique caption.", "hashtags": ["#nature"]},
            {"caption": "Third unique caption.", "hashtags": ["#vibes"]},
        ],
    ).model_dump_json()

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = [
        _make_chat_completion("{invalid json"),
        _make_chat_completion(valid_json),
    ]

    settings = Settings(
        OPENROUTER_API_KEY="test-key",
        BACKUP_MODEL="",
        LLM_MAX_RETRIES=1,
        LLM_TIMEOUT_SECONDS=5,
    )
    service = OpenRouterCaptionService(settings=settings, client=mock_client)

    result = asyncio.run(
        service.generate_platform_captions(
            platform=PlatformEnum.instagram,
            description="Sunset at the beach",
        )
    )
    assert result.status == "success"
    assert len(result.captions) == 3
    assert result.captions[0].hashtags == ["#travel", "#sun"]
    assert mock_client.chat.completions.create.call_count == 2


def test_llm_service_handles_timeout():
    def slow_call(**kwargs):
        time.sleep(0.5)
        return _make_chat_completion("{}")

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = slow_call

    settings = Settings(
        OPENROUTER_API_KEY="test-key",
        BACKUP_MODEL="",
        LLM_MAX_RETRIES=0,
        LLM_TIMEOUT_SECONDS=1,
    )
    service = OpenRouterCaptionService(settings=settings, client=mock_client)
    service.settings.LLM_TIMEOUT_SECONDS = 0.05

    result = asyncio.run(
        service.generate_platform_captions(
            platform=PlatformEnum.x,
            description="Quick update",
        )
    )
    assert result.status == "failed"
    assert "timed out" in (result.error or "").lower()


def test_llm_service_falls_back_to_backup_model_on_rate_limit():
    valid_json = PlatformCaptionsResponse(
        platform=PlatformEnum.linkedin,
        captions=[
            {"caption": "First backup caption.", "hashtags": ["#Growth"]},
            {"caption": "Second backup caption.", "hashtags": ["#Team"]},
            {"caption": "Third backup caption.", "hashtags": ["#Milestone"]},
        ],
    ).model_dump_json()

    mock_response = httpx.Response(
        status_code=429,
        request=httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions"),
    )
    rate_limit_err = RateLimitError("Rate limit exceeded", response=mock_response, body=None)

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = [
        rate_limit_err,
        _make_chat_completion(valid_json),
    ]

    settings = Settings(
        OPENROUTER_API_KEY="test-key",
        OPENROUTER_MODEL="nvidia/nemotron-3.5-super-vl:free",
        BACKUP_MODEL="google/gemma-4-26b-a4b-it:free",
        LLM_MAX_RETRIES=2,
    )
    service = OpenRouterCaptionService(settings=settings, client=mock_client)

    result = asyncio.run(
        service.generate_platform_captions(
            platform=PlatformEnum.linkedin,
            description="Team milestone",
        )
    )
    assert result.status == "success"
    assert len(result.captions) == 3
    assert mock_client.chat.completions.create.call_count == 2
    first_call_model = mock_client.chat.completions.create.call_args_list[0].kwargs["model"]
    second_call_model = mock_client.chat.completions.create.call_args_list[1].kwargs["model"]
    assert first_call_model == "nvidia/nemotron-3.5-super-vl:free"
    assert second_call_model == "google/gemma-4-26b-a4b-it:free"


def test_llm_service_skips_text_only_backup_for_image_requests():
    mock_response = httpx.Response(
        status_code=429,
        request=httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions"),
    )
    rate_limit_err = RateLimitError("Rate limit exceeded", response=mock_response, body=None)

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = rate_limit_err

    settings = Settings(
        OPENROUTER_API_KEY="test-key",
        OPENROUTER_MODEL="nvidia/nemotron-3.5-super-vl:free",
        BACKUP_MODEL="meta-llama/llama-3.3-70b-instruct:free",
        LLM_MAX_RETRIES=0,
    )
    service = OpenRouterCaptionService(settings=settings, client=mock_client)

    result = asyncio.run(
        service.generate_platform_captions(
            platform=PlatformEnum.instagram,
            description=None,
            image_bytes=b"fake-png-bytes",
            image_mime_type="image/png",
        )
    )
    assert result.status == "failed"
    # Must NOT have attempted the text-only backup model
    assert mock_client.chat.completions.create.call_count == 1


def test_supabase_service_raises_when_unconfigured():
    settings = Settings(SUPABASE_URL="", SUPABASE_SECRET_KEY="")
    service = SupabaseService(settings=settings)
    with pytest.raises(SupabaseServiceError) as exc_info:
        service._get_client()
    assert exc_info.value.status_code == 503
