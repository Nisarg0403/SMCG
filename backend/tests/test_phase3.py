from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import get_current_user
from app.main import app
from app.routes.account import get_supabase_service as get_acct_supa
from app.routes.caption import get_usage_service as get_cap_usage
from app.routes.usage import get_usage_service
from app.services.auth_service import AuthenticatedUser
from app.services.llm_service import OpenRouterCaptionService
from app.services.usage_service import UsageService


@pytest.fixture
def client():
    app.dependency_overrides.clear()
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def test_readiness_endpoint_and_request_id_header(client: TestClient):
    res = client.get("/api/ready")
    assert res.status_code in (200, 503)
    assert "X-Request-ID" in res.headers
    assert "checks" in res.json()


def test_allow_paid_fallback_blocks_paid_models():
    svc_free_only = OpenRouterCaptionService(
        settings=Settings(
            OPENROUTER_MODEL="nvidia/nemotron-3.5-super-vl:free",
            BACKUP_MODEL="openai/gpt-4o",
            ALLOW_PAID_FALLBACK=False,
        )
    )
    assert svc_free_only._get_candidate_models(has_media=True) == [
        "nvidia/nemotron-3.5-super-vl:free"
    ]

    svc_paid_allowed = OpenRouterCaptionService(
        settings=Settings(
            OPENROUTER_MODEL="nvidia/nemotron-3.5-super-vl:free",
            BACKUP_MODEL="openai/gpt-4o",
            ALLOW_PAID_FALLBACK=True,
        )
    )
    assert svc_paid_allowed._get_candidate_models(has_media=True) == [
        "nvidia/nemotron-3.5-super-vl:free",
        "openai/gpt-4o",
    ]


def test_usage_endpoint_and_daily_quota_limit(client: TestClient):
    user = AuthenticatedUser(user_id="user-quota", email="q@test.com", access_token="tok")
    mock_usage = MagicMock(spec=UsageService)
    mock_usage.get_user_usage_summary.return_value = {
        "used_today": 3,
        "daily_limit": 50,
        "remaining_today": 47,
    }
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_usage_service] = lambda: mock_usage

    res = client.get("/api/usage")
    assert res.status_code == 200
    assert res.json()["remaining_today"] == 47


def test_daily_quota_blocks_when_exceeded(client: TestClient):
    from fastapi import HTTPException

    mock_usage = MagicMock(spec=UsageService)
    mock_usage.check_rate_limit_and_quota.side_effect = HTTPException(
        status_code=429,
        detail="Daily generation limit (15) reached. Please try again tomorrow.",
    )
    app.dependency_overrides[get_cap_usage] = lambda: mock_usage

    res = client.post(
        "/api/generate",
        data={"description": "Hello", "platforms": "instagram"},
    )
    assert res.status_code == 429
    assert "limit" in res.json()["detail"].lower()


def test_account_deletion_requires_auth_and_deletes_data(client: TestClient):
    assert client.delete("/api/account").status_code == 401

    user = AuthenticatedUser(user_id="user-del", email="del@test.com", access_token="tok")
    mock_supa = MagicMock()
    mock_client = MagicMock()
    mock_supa._get_client.return_value = mock_client

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_acct_supa] = lambda: mock_supa

    res = client.delete("/api/account")
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"
