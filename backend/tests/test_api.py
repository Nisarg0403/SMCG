import io
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import Settings
from app.core.security import get_current_user
from app.main import app
from app.routes.caption import get_llm_service
from app.routes.generation import get_supabase_service
from app.schemas.caption import (
    CaptionItem,
    PlatformEnum,
    PlatformResult,
    SaveGenerationResponse,
)
from app.services.auth_service import AuthenticatedUser
from app.services.supabase_service import SupabaseServiceError


def make_test_image_bytes(fmt: str = "PNG", size: tuple[int, int] = (100, 100)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(120, 80, 200))
    img.save(buf, format=fmt)
    return buf.getvalue()


def make_platform_result(platform: PlatformEnum) -> PlatformResult:
    return PlatformResult(
        platform=platform,
        status="success",
        captions=[
            CaptionItem(
                caption=f"First unique {platform.value} caption about the moment.",
                hashtags=["#Moment", "#Travel"],
            ),
            CaptionItem(
                caption=f"Second distinct {platform.value} perspective with fresh wording.",
                hashtags=["#Lifestyle", "#Explore"],
            ),
            CaptionItem(
                caption=f"Third creative {platform.value} angle to engage readers.",
                hashtags=["#Stories", "#Inspiration"],
            ),
        ],
    )


@pytest.fixture
def client():
    app.dependency_overrides.clear()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_endpoint(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["llm_provider"] == "openrouter"
    assert "llm_configured" in data
    assert "supabase_configured" in data


@pytest.mark.parametrize(
    "platform",
    ["instagram", "linkedin", "x"],
)
def test_text_only_single_platform(client: TestClient, platform: str):
    mock_llm = MagicMock()
    mock_llm.generate_all_platforms = AsyncMock(
        return_value={platform: make_platform_result(PlatformEnum(platform))}
    )
    app.dependency_overrides[get_llm_service] = lambda: mock_llm

    res = client.post(
        "/api/generate",
        data={
            "description": "Enjoyed a peaceful morning walk in Manali.",
            "platforms": platform,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "success"
    assert body["input_mode"] == "text"
    assert len(body["results"][platform]["captions"]) == 3


@pytest.mark.parametrize(
    "platform",
    ["instagram", "linkedin", "x"],
)
def test_image_only_single_platform(client: TestClient, platform: str):
    mock_llm = MagicMock()
    mock_llm.generate_all_platforms = AsyncMock(
        return_value={platform: make_platform_result(PlatformEnum(platform))}
    )
    app.dependency_overrides[get_llm_service] = lambda: mock_llm

    img_bytes = make_test_image_bytes("PNG")
    res = client.post(
        "/api/generate",
        data={"platforms": platform},
        files={"image": ("photo.png", img_bytes, "image/png")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "success"
    assert body["input_mode"] == "image"
    assert len(body["results"][platform]["captions"]) == 3


@pytest.mark.parametrize(
    "platform",
    ["instagram", "linkedin", "x"],
)
def test_image_and_description_single_platform(client: TestClient, platform: str):
    mock_llm = MagicMock()
    mock_llm.generate_all_platforms = AsyncMock(
        return_value={platform: make_platform_result(PlatformEnum(platform))}
    )
    app.dependency_overrides[get_llm_service] = lambda: mock_llm

    img_bytes = make_test_image_bytes("JPEG")
    res = client.post(
        "/api/generate",
        data={
            "description": "First solo trip to the mountains.",
            "platforms": platform,
        },
        files={"image": ("mountain.jpg", img_bytes, "image/jpeg")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "success"
    assert body["input_mode"] == "image_description"
    assert len(body["results"][platform]["captions"]) == 3


def test_image_and_description_all_three_platforms(client: TestClient):
    mock_llm = MagicMock()
    mock_llm.generate_all_platforms = AsyncMock(
        return_value={
            "instagram": make_platform_result(PlatformEnum.instagram),
            "linkedin": make_platform_result(PlatformEnum.linkedin),
            "x": make_platform_result(PlatformEnum.x),
        }
    )
    app.dependency_overrides[get_llm_service] = lambda: mock_llm

    img_bytes = make_test_image_bytes("WEBP")
    res = client.post(
        "/api/generate",
        data={
            "description": "Launching our new workspace setup today.",
            "platforms": ["instagram", "linkedin", "x"],
        },
        files={"image": ("desk.webp", img_bytes, "image/webp")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "success"
    assert set(body["results"].keys()) == {"instagram", "linkedin", "x"}
    for plat in ["instagram", "linkedin", "x"]:
        assert len(body["results"][plat]["captions"]) == 3


def test_partial_platform_failure_preserves_successes(client: TestClient):
    mock_llm = MagicMock()
    mock_llm.generate_all_platforms = AsyncMock(
        return_value={
            "instagram": make_platform_result(PlatformEnum.instagram),
            "x": PlatformResult(
                platform=PlatformEnum.x,
                status="failed",
                captions=[],
                error="AI generation timed out. Please try again.",
            ),
        }
    )
    app.dependency_overrides[get_llm_service] = lambda: mock_llm

    res = client.post(
        "/api/generate",
        data={
            "description": "Coffee and code.",
            "platforms": ["instagram", "x"],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "partial_success"
    assert body["results"]["instagram"]["status"] == "success"
    assert body["results"]["x"]["status"] == "failed"


def test_validation_empty_input(client: TestClient):
    res = client.post("/api/generate", data={"platforms": "instagram"})
    assert res.status_code == 400
    assert "please provide a text description" in res.json()["detail"].lower()


def test_validation_no_platform_selected(client: TestClient):
    res = client.post(
        "/api/generate",
        data={"description": "Hello world", "platforms": ""},
    )
    assert res.status_code == 400


def test_validation_invalid_platform(client: TestClient):
    res = client.post(
        "/api/generate",
        data={"description": "Hello world", "platforms": "tiktok"},
    )
    assert res.status_code == 400


def test_validation_unsupported_image_type(client: TestClient):
    res = client.post(
        "/api/generate",
        data={"platforms": "instagram"},
        files={"image": ("anim.gif", b"GIF89a1234567890", "image/gif")},
    )
    assert res.status_code == 415


def test_validation_oversized_image(client: TestClient):
    from app.core.config import get_settings

    app.dependency_overrides[get_settings] = lambda: Settings(MAX_IMAGE_SIZE_MB=10)
    oversized = b"\x89PNG\r\n\x1a\n" + b"0" * (10 * 1024 * 1024 + 100)
    res = client.post(
        "/api/generate",
        data={"platforms": "instagram"},
        files={"image": ("huge.png", oversized, "image/png")},
    )
    assert res.status_code == 413


def test_validation_invalid_image_content(client: TestClient):
    res = client.post(
        "/api/generate",
        data={"platforms": "instagram"},
        files={"image": ("fake.jpg", b"not-actually-a-jpeg-image", "image/jpeg")},
    )
    assert res.status_code == 400


def test_save_generation_success(client: TestClient):
    mock_supa = MagicMock()
    mock_supa.save_generation.return_value = SaveGenerationResponse(
        status="saved",
        id="11111111-2222-3333-4444-555555555555",
        created_at="2026-12-02T18:00:00Z",
        message="Generation saved successfully.",
    )
    app.dependency_overrides[get_supabase_service] = lambda: mock_supa
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="user-1", email="u1@example.com", access_token="tok"
    )

    payload = {
        "input_mode": "text",
        "description": "Test description",
        "platforms": ["instagram"],
        "model_name": "nvidia/nemotron-3.5-super-vl:free",
        "generated_results": {
            "instagram": make_platform_result(PlatformEnum.instagram).model_dump(mode="json")
        },
    }
    res = client.post("/api/generations", json=payload)
    assert res.status_code == 201
    assert res.json()["status"] == "saved"
    assert res.json()["id"] == "11111111-2222-3333-4444-555555555555"


def test_save_generation_supabase_connection_failure(client: TestClient):
    mock_supa = MagicMock()
    mock_supa.save_generation.side_effect = SupabaseServiceError(
        "Supabase credentials are not configured on the server.",
        status_code=503,
    )
    app.dependency_overrides[get_supabase_service] = lambda: mock_supa
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="user-1", email="u1@example.com", access_token="tok"
    )

    payload = {
        "input_mode": "text",
        "description": "Test description",
        "platforms": ["instagram"],
        "model_name": "nvidia/nemotron-3.5-super-vl:free",
        "generated_results": {
            "instagram": make_platform_result(PlatformEnum.instagram).model_dump(mode="json")
        },
    }
    res = client.post("/api/generations", json=payload)
    assert res.status_code == 503


def test_save_generation_supabase_insert_failure(client: TestClient):
    mock_supa = MagicMock()
    mock_supa.save_generation.side_effect = SupabaseServiceError(
        "Failed to save caption generation to the database.",
        status_code=502,
    )
    app.dependency_overrides[get_supabase_service] = lambda: mock_supa
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="user-1", email="u1@example.com", access_token="tok"
    )

    payload = {
        "input_mode": "text",
        "description": "Test description",
        "platforms": ["instagram"],
        "model_name": "nvidia/nemotron-3.5-super-vl:free",
        "generated_results": {
            "instagram": make_platform_result(PlatformEnum.instagram).model_dump(mode="json")
        },
    }
    res = client.post("/api/generations", json=payload)
    assert res.status_code == 502
