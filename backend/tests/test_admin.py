import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.main import app
from app.routes.admin import get_admin_service
from app.schemas.caption import PlatformCaptionsResponse, PlatformEnum
from app.services.admin_service import AdminService
from app.services.ai_usage_service import AIUsageService
from app.services.auth_service import AuthenticatedUser
from app.services.llm_service import OpenRouterCaptionService


@pytest.fixture
def client():
    app.dependency_overrides.clear()
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def test_admin_endpoints_reject_unauthenticated(client: TestClient):
    for path in (
        "/api/admin/me",
        "/api/admin/overview",
        "/api/admin/analytics",
        "/api/admin/users",
        "/api/admin/ai-usage",
        "/api/admin/model-performance",
        "/api/admin/system-health",
        "/api/admin/activity-logs",
    ):
        assert client.get(path).status_code == 401


def test_admin_endpoints_reject_normal_users(client: TestClient):
    normal_user = AuthenticatedUser(
        user_id="regular-user-1",
        email="regular@example.com",
        access_token="tok",
        app_role=None,
    )
    app.dependency_overrides[get_current_user] = lambda: normal_user
    app.dependency_overrides[get_settings] = lambda: Settings(
        ADMIN_EMAILS="nisargvakharia92@gmail.com"
    )

    for path in (
        "/api/admin/me",
        "/api/admin/overview",
        "/api/admin/users",
        "/api/admin/ai-usage",
        "/api/admin/model-performance",
        "/api/admin/system-health",
        "/api/admin/activity-logs",
    ):
        res = client.get(path)
        assert res.status_code == 403


def test_admin_endpoints_allow_owner_and_app_metadata_admin(client: TestClient):
    owner = AuthenticatedUser(
        user_id="owner-1",
        email="nisargvakharia92@gmail.com",
        access_token="tok",
        app_role=None,
    )
    mock_admin_svc = MagicMock(spec=AdminService)
    mock_admin_svc.get_overview.return_value = {"range": "7d", "generations": {"total_generations": 5}}

    app.dependency_overrides[get_current_user] = lambda: owner
    app.dependency_overrides[get_settings] = lambda: Settings(
        ADMIN_EMAILS="nisargvakharia92@gmail.com"
    )
    app.dependency_overrides[get_admin_service] = lambda: mock_admin_svc

    me_res = client.get("/api/admin/me")
    assert me_res.status_code == 200
    assert me_res.json()["is_admin"] is True

    ov_res = client.get("/api/admin/overview?range=30d")
    assert ov_res.status_code == 200
    assert ov_res.json()["generations"]["total_generations"] == 5


def test_openrouter_extracts_actual_usage_and_cost():
    valid_json = PlatformCaptionsResponse(
        platform=PlatformEnum.instagram,
        captions=[
            {"caption": "First caption.", "hashtags": ["#A"]},
            {"caption": "Second caption.", "hashtags": ["#B"]},
            {"caption": "Third caption.", "hashtags": ["#C"]},
        ],
    ).model_dump_json()

    fake_usage = SimpleNamespace(
        prompt_tokens=120,
        completion_tokens=85,
        total_tokens=205,
        cost=0.00042,
    )
    fake_resp = SimpleNamespace(
        id="gen-openrouter-999",
        provider="Nvidia",
        usage=fake_usage,
        choices=[SimpleNamespace(message=SimpleNamespace(content=valid_json))],
    )

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = fake_resp

    svc = OpenRouterCaptionService(
        settings=Settings(OPENROUTER_API_KEY="test-key", BACKUP_MODEL=""),
        client=mock_client,
    )
    result = asyncio.run(svc.generate_platform_captions(PlatformEnum.instagram, "Sunset"))
    assert result.status == "success"
    assert len(result.attempts) == 1
    att = result.attempts[0]
    assert att["generation_id"] == "gen-openrouter-999"
    assert att["provider"] == "Nvidia"
    assert att["prompt_tokens"] == 120
    assert att["completion_tokens"] == 85
    assert att["total_tokens"] == 205
    assert att["cost_usd"] == 0.00042
    assert att["cost_is_actual"] is True


def test_ai_usage_service_upserts_idempotently():
    mock_supa = MagicMock()
    mock_supa.check_configured.return_value = True
    mock_client = MagicMock()
    mock_supa._get_client.return_value = mock_client

    svc = AIUsageService(settings=Settings(), supabase_service=mock_supa)
    svc.log_attempts(
        request_id="req-abc",
        user_id="user-1",
        input_type="text",
        attempts=[
            {
                "platform": "instagram",
                "model_name": "nvidia/nemotron-3.5-super-vl:free",
                "provider": "openrouter",
                "prompt_tokens": 100,
                "completion_tokens": 50,
                "total_tokens": 150,
                "cost_usd": None,
                "cost_is_actual": False,
                "latency_ms": 800,
                "status": "success",
                "fallback_used": False,
            }
        ],
    )
    mock_client.table.assert_called_with("ai_usage_logs")
    mock_client.table.return_value.upsert.assert_called_once()


def test_admin_service_aggregates_actual_costs_without_fabricating():
    mock_supa = MagicMock()
    mock_supa.check_configured.return_value = True
    mock_posthog = MagicMock()
    mock_posthog.get_analytics_summary.return_value = {
        "configured": False,
        "total_visitors": None,
        "unique_visitors": None,
        "total_page_views": None,
    }

    admin_svc = AdminService(
        settings=Settings(USD_TO_INR_RATE=84.0),
        supabase_service=mock_supa,
        posthog_service=mock_posthog,
    )
    admin_svc._get_usd_to_inr_rate = MagicMock(return_value=(84.0, "live"))
    admin_svc._fetch_usage_logs = MagicMock(
        return_value=[
            {
                "model_name": "nvidia/nemotron-3.5-super-vl:free",
                "input_type": "text",
                "platforms": ["instagram"],
                "cost_usd": 0.001,
                "cost_is_actual": True,
                "latency_ms": 500,
                "status": "success",
                "fallback_used": False,
                "created_at": "2026-12-03T00:00:00Z",
            },
            {
                "model_name": "nvidia/nemotron-3.5-super-vl:free",
                "input_type": "image",
                "platforms": ["x"],
                "cost_usd": None,
                "cost_is_actual": False,
                "latency_ms": 900,
                "status": "failed",
                "fallback_used": False,
                "created_at": "2026-12-03T00:05:00Z",
            },
        ]
    )
    admin_svc._fetch_all_auth_users = MagicMock(return_value=[])

    ov = admin_svc.get_overview(range_key="7d")
    assert ov["generations"]["total_generations"] == 2
    assert ov["generations"]["successful_generations"] == 1
    assert ov["generations"]["failed_generations"] == 1
    assert ov["costs"]["total_ai_expenditure_usd"] == 0.001
    assert ov["costs"]["total_ai_expenditure_inr"] == 0.08
