import base64
import hashlib
import hmac
import json
import time
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app
from app.routes.email_hook import get_email_service
from app.services.email_service import EmailService, build_auth_email_content


def _sign_payload(raw_bytes: bytes, raw_secret: bytes, msg_id: str, ts: str) -> str:
    signed = f"{msg_id}.{ts}.".encode("utf-8") + raw_bytes
    sig = base64.b64encode(hmac.new(raw_secret, signed, hashlib.sha256).digest()).decode("utf-8")
    return f"v1,{sig}"


@pytest.fixture
def client():
    app.dependency_overrides.clear()
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def test_build_auth_email_content_formats_verify_url():
    subject, text, html = build_auth_email_content(
        supabase_url="https://xyz.supabase.co",
        action_type="signup",
        token_hash="abc123",
        redirect_to="https://smcg-05-02.vercel.app",
        token="654321",
    )
    assert "Confirm" in subject
    assert "https://xyz.supabase.co/auth/v1/verify?token=abc123&type=signup" in text
    assert "654321" in html


def test_send_email_hook_rejects_invalid_signature(client: TestClient):
    app.dependency_overrides[get_settings] = lambda: Settings(
        SEND_EMAIL_HOOK_SECRET="v1,whsec_" + base64.b64encode(b"supersecretkey").decode("utf-8")
    )
    res = client.post(
        "/api/hooks/send-email",
        json={"user": {"email": "u@test.com"}, "email_data": {"token_hash": "x"}},
        headers={
            "webhook-id": "msg_1",
            "webhook-timestamp": str(int(time.time())),
            "webhook-signature": "v1,invalidsignature",
        },
    )
    assert res.status_code == 401


def test_send_email_hook_verifies_signature_and_dispatches(client: TestClient):
    raw_secret = b"my-webhook-secret-key"
    b64_secret = base64.b64encode(raw_secret).decode("utf-8")

    mock_email = MagicMock(spec=EmailService)
    app.dependency_overrides[get_settings] = lambda: Settings(
        SUPABASE_URL="https://xyz.supabase.co",
        SEND_EMAIL_HOOK_SECRET=f"v1,whsec_{b64_secret}",
    )
    app.dependency_overrides[get_email_service] = lambda: mock_email

    payload = {
        "user": {"id": "u-1", "email": "creator@example.com"},
        "email_data": {
            "token": "123456",
            "token_hash": "hash_xyz",
            "redirect_to": "https://smcg-05-02.vercel.app",
            "email_action_type": "recovery",
        },
    }
    raw_bytes = json.dumps(payload).encode("utf-8")
    msg_id = "msg_test_123"
    ts = str(int(time.time()))
    sig = _sign_payload(raw_bytes, raw_secret, msg_id, ts)

    res = client.post(
        "/api/hooks/send-email",
        content=raw_bytes,
        headers={
            "Content-Type": "application/json",
            "webhook-id": msg_id,
            "webhook-timestamp": ts,
            "webhook-signature": sig,
        },
    )
    assert res.status_code == 200
    assert res.json()["status"] == "sent"
    mock_email.send_email.assert_called_once()
    call_kwargs = mock_email.send_email.call_args.kwargs
    assert call_kwargs["to_email"] == "creator@example.com"
    assert "Reset" in call_kwargs["subject"]
