import asyncio
import os
import subprocess
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.main import app
from app.prompts.instagram import build_instagram_prompt
from app.prompts.linkedin import build_linkedin_prompt
from app.prompts.x import build_x_prompt
from app.routes.caption import get_llm_service
from app.routes.favorites import get_supabase_service as get_fav_supa
from app.routes.history import get_supabase_service as get_hist_supa
from app.routes.preferences import get_supabase_service as get_pref_supa
from app.schemas.caption import (
    CaptionItem,
    PersonalizationSettings,
    PlatformCaptionsResponse,
    PlatformEnum,
    PlatformResult,
)
from app.schemas.generation import (
    FavoriteCaptionItem,
    GenerationHistoryItem,
    PaginatedFavoritesResponse,
    PaginatedHistoryResponse,
)
from app.schemas.preferences import UserPreferencesSchema
from app.services.auth_service import AuthenticatedUser, SupabaseAuthService
from app.services.llm_service import OpenRouterCaptionService
from app.services.supabase_service import SupabaseServiceError
from app.services.video_service import (
    VideoMetadata,
    VideoValidationError,
    compute_sample_timestamps,
    get_ffmpeg_binary,
    validate_video_upload,
)


def _make_sample_mp4(duration_sec: float = 2.0) -> bytes:
    ffmpeg_exe = get_ffmpeg_binary()
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
        tmp_path = tf.name
    try:
        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-f",
                "lavfi",
                "-i",
                f"testsrc=duration={duration_sec}:size=320x240:rate=10",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                tmp_path,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with open(tmp_path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def _make_result(platform: PlatformEnum) -> PlatformResult:
    return PlatformResult(
        platform=platform,
        status="success",
        captions=[
            CaptionItem(caption=f"First {platform.value} caption.", hashtags=["#Video"]),
            CaptionItem(caption=f"Second {platform.value} caption.", hashtags=["#Story"]),
            CaptionItem(caption=f"Third {platform.value} caption.", hashtags=["#Scene"]),
        ],
    )


@pytest.fixture
def client():
    app.dependency_overrides.clear()
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


# ------------------------------------------------------------------
# Video Validation & Processing Tests
# ------------------------------------------------------------------
def test_compute_sample_timestamps_covers_clip():
    ts = compute_sample_timestamps(20.0, max_frames=6)
    assert len(ts) == 6
    assert ts[0] < 1.0
    assert ts[-1] > 19.0
    assert ts == sorted(ts)


def test_video_validation_accepts_valid_mp4():
    mp4_bytes = _make_sample_mp4(2.0)
    meta = validate_video_upload(
        raw_bytes=mp4_bytes,
        filename="clip.mp4",
        content_type="video/mp4",
        max_size_bytes=25 * 1024 * 1024,
        max_duration_seconds=60,
    )
    assert meta.container_format == "mp4"
    assert 1.5 <= meta.duration_seconds <= 2.5


def test_video_validation_rejects_unsupported_format():
    with pytest.raises(VideoValidationError) as exc:
        validate_video_upload(
            raw_bytes=b"RIFF1234AVI ",
            filename="clip.avi",
            content_type="video/x-msvideo",
            max_size_bytes=25 * 1024 * 1024,
            max_duration_seconds=60,
        )
    assert exc.value.status_code == 415


def test_video_validation_rejects_oversized_video():
    oversized = b"\x00\x00\x00\x18ftypmp42" + b"0" * (25 * 1024 * 1024 + 10)
    with pytest.raises(VideoValidationError) as exc:
        validate_video_upload(
            raw_bytes=oversized,
            filename="big.mp4",
            content_type="video/mp4",
            max_size_bytes=25 * 1024 * 1024,
            max_duration_seconds=60,
        )
    assert exc.value.status_code == 413


def test_video_validation_rejects_corrupted_signature():
    with pytest.raises(VideoValidationError) as exc:
        validate_video_upload(
            raw_bytes=b"not-a-real-mp4-file-content",
            filename="fake.mp4",
            content_type="video/mp4",
            max_size_bytes=25 * 1024 * 1024,
            max_duration_seconds=60,
        )
    assert exc.value.status_code == 400


def test_video_validation_rejects_exceeding_duration():
    mp4_bytes = _make_sample_mp4(3.0)
    with pytest.raises(VideoValidationError) as exc:
        validate_video_upload(
            raw_bytes=mp4_bytes,
            filename="clip.mp4",
            content_type="video/mp4",
            max_size_bytes=25 * 1024 * 1024,
            max_duration_seconds=2,
        )
    assert exc.value.status_code == 400
    assert "exceeds" in exc.value.message.lower()


def test_video_only_and_video_description_endpoints(client: TestClient):
    mp4_bytes = _make_sample_mp4(2.0)
    mock_llm = MagicMock()
    mock_llm.generate_for_video = AsyncMock(
        return_value=({"instagram": _make_result(PlatformEnum.instagram)}, "ffmpeg_frames")
    )
    app.dependency_overrides[get_llm_service] = lambda: mock_llm
    app.dependency_overrides[get_settings] = lambda: Settings(
        OPENROUTER_API_KEY="test-key", MAX_VIDEO_SIZE_MB=25, MAX_VIDEO_DURATION_SECONDS=60
    )

    # Video-only
    res1 = client.post(
        "/api/generate",
        data={"platforms": "instagram", "tone": "aesthetic", "language": "hinglish"},
        files={"video": ("clip.mp4", mp4_bytes, "video/mp4")},
    )
    assert res1.status_code == 200
    assert res1.json()["input_mode"] == "video"
    assert res1.json()["video_processing_mode"] == "ffmpeg_frames"

    # Video + description
    res2 = client.post(
        "/api/generate",
        data={"platforms": "instagram", "description": "Road trip with friends"},
        files={"video": ("clip.mp4", mp4_bytes, "video/mp4")},
    )
    assert res2.status_code == 200
    assert res2.json()["input_mode"] == "video_description"


def test_llm_video_falls_back_to_ffmpeg_frames_when_native_fails():
    mp4_bytes = _make_sample_mp4(2.0)
    meta = VideoMetadata(
        duration_seconds=2.0, width=320, height=240, mime_type="video/mp4", container_format="mp4"
    )
    valid_json = PlatformCaptionsResponse(
        platform=PlatformEnum.x,
        captions=[
            {"caption": "First video frame story.", "hashtags": ["#Video"]},
            {"caption": "Second video frame angle.", "hashtags": ["#Clip"]},
            {"caption": "Third video frame takeaway.", "hashtags": ["#Share"]},
        ],
    ).model_dump_json()

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=valid_json))]
    )

    settings = Settings(OPENROUTER_API_KEY="test-key", BACKUP_MODEL="", LLM_MAX_RETRIES=0)
    svc = OpenRouterCaptionService(settings=settings, client=mock_client)

    with patch.object(
        svc, "_call_openrouter_native_video_sync", side_effect=RuntimeError("402 Payment Required")
    ):
        results, mode = asyncio.run(
            svc.generate_for_video(
                platforms=[PlatformEnum.x],
                description="Outdoor clip",
                video_bytes=mp4_bytes,
                video_metadata=meta,
            )
        )

    assert mode == "ffmpeg_frames"
    assert results["x"].status == "success"
    assert len(results["x"].captions) == 3
    sent_content = mock_client.chat.completions.create.call_args.kwargs["messages"][0]["content"]
    image_parts = [p for p in sent_content if p.get("type") == "image_url"]
    assert len(image_parts) >= 2


# ------------------------------------------------------------------
# Personalization Prompt Tests
# ------------------------------------------------------------------
@pytest.mark.parametrize("lang", ["english", "hindi", "gujarati", "hinglish"])
def test_personalization_prompts_reflect_settings(lang: str):
    pers = PersonalizationSettings(
        tone="funny",
        language=lang,
        audience="students",
        emoji_preference="no",
        caption_length="short",
        cta="Tag your study buddy",
    )
    ig_prompt = build_instagram_prompt("Exam week!", media_type="none", personalization=pers)
    li_prompt = build_linkedin_prompt("Exam week!", media_type="none", personalization=pers)
    x_prompt = build_x_prompt("Exam week!", media_type="none", personalization=pers)

    for p in (ig_prompt, li_prompt, x_prompt):
        assert "Funny" in p
        assert "Do NOT use any emojis" in p
        assert "Tag your study buddy" in p
        assert "Students" in p


# ------------------------------------------------------------------
# Auth & Protected Endpoints + Cross-User Isolation Tests
# ------------------------------------------------------------------
def test_protected_routes_require_auth(client: TestClient):
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/favorites").status_code == 401
    assert client.get("/api/preferences").status_code == 401
    assert client.post(
        "/api/generations",
        json={
            "input_mode": "text",
            "platforms": ["instagram"],
            "model_name": "m",
            "generated_results": {"instagram": _make_result(PlatformEnum.instagram).model_dump(mode="json")},
        },
    ).status_code == 401


def test_auth_service_accepts_typeddict_claims_response():
    mock_client = MagicMock()
    mock_client.auth.get_claims.return_value = {
        "claims": {"sub": "user-xyz", "email": "user@example.com"},
        "headers": {"alg": "ES256"},
        "signature": b"sig",
    }
    auth_svc = SupabaseAuthService(
        settings=Settings(SUPABASE_URL="https://x.supabase.co", SUPABASE_PUBLISHABLE_KEY="pk"),
        client=mock_client,
    )
    user = auth_svc.verify_access_token("valid.jwt.token")
    assert user.user_id == "user-xyz"
    assert user.email == "user@example.com"


def test_auth_service_rejects_expired_or_invalid_token():
    mock_client = MagicMock()
    mock_client.auth.get_claims.side_effect = ValueError("JWT expired")
    mock_client.auth.get_user.side_effect = ValueError("JWT expired")
    auth_svc = SupabaseAuthService(
        settings=Settings(SUPABASE_URL="https://x.supabase.co", SUPABASE_PUBLISHABLE_KEY="pk"),
        client=mock_client,
    )
    with pytest.raises(HTTPException) as exc:
        auth_svc.verify_access_token("expired.jwt.token")
    assert exc.value.status_code == 401


def test_history_favorites_preferences_and_cross_user_isolation(client: TestClient):
    user_a = AuthenticatedUser(user_id="user-a", email="a@test.com", access_token="tok-a")
    mock_supa = MagicMock()
    mock_supa.list_history.return_value = PaginatedHistoryResponse(
        items=[
            GenerationHistoryItem(
                id="gen-1",
                user_id="user-a",
                input_mode="text",
                description="My trip",
                platforms=["instagram"],
                generated_results={},
                model_name="nvidia/nemotron-3.5-super-vl:free",
            )
        ],
        total=1,
        page=1,
        page_size=12,
    )
    # Simulate User A trying to access User B's record -> 404
    mock_supa.get_history_item.side_effect = SupabaseServiceError("Generation not found.", status_code=404)
    mock_supa.save_favorite.return_value = FavoriteCaptionItem(
        id="fav-1",
        user_id="user-a",
        generation_id="gen-1",
        platform="instagram",
        caption_text="Saved caption",
        hashtags=["#Trip"],
    )
    mock_supa.list_favorites.return_value = PaginatedFavoritesResponse(
        items=[], total=0, page=1, page_size=15
    )
    mock_supa.get_preferences.return_value = UserPreferencesSchema(default_tone="witty")
    mock_supa.upsert_preferences.return_value = UserPreferencesSchema(
        default_tone="professional", default_language="hinglish"
    )

    app.dependency_overrides[get_current_user] = lambda: user_a
    app.dependency_overrides[get_hist_supa] = lambda: mock_supa
    app.dependency_overrides[get_fav_supa] = lambda: mock_supa
    app.dependency_overrides[get_pref_supa] = lambda: mock_supa

    assert client.get("/api/history").status_code == 200
    assert client.get("/api/history/user-b-gen").status_code == 404

    fav_res = client.post(
        "/api/favorites",
        json={"platform": "instagram", "caption_text": "Saved caption", "hashtags": ["#Trip"]},
    )
    assert fav_res.status_code == 201
    assert client.get("/api/favorites").status_code == 200

    pref_res = client.put(
        "/api/preferences",
        json={
            "default_tone": "professional",
            "default_language": "hinglish",
            "default_audience": "professionals",
            "emoji_preference": "auto",
            "caption_length": "medium",
        },
    )
    assert pref_res.status_code == 200
    assert pref_res.json()["default_tone"] == "professional"
