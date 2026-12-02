import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.services.email_service import (
    EmailDeliveryError,
    EmailService,
    WebhookVerificationError,
    build_auth_email_content,
    verify_standard_webhook,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/hooks", tags=["Email Hook"])


def get_email_service(settings: Settings = Depends(get_settings)) -> EmailService:
    return EmailService(settings=settings)


@router.post("/send-email", status_code=200)
async def supabase_send_email_hook(
    request: Request,
    settings: Settings = Depends(get_settings),
    email_service: EmailService = Depends(get_email_service),
) -> dict[str, str]:
    """
    Supabase Auth 'Send Email' HTTP Hook endpoint.
    Verifies Standard Webhooks signature and sends verification/reset emails
    through the configured SMTP or Resend provider.
    """
    raw_body = await request.body()

    try:
        verify_standard_webhook(
            raw_body=raw_body,
            webhook_id=request.headers.get("webhook-id"),
            webhook_timestamp=request.headers.get("webhook-timestamp"),
            webhook_signature=request.headers.get("webhook-signature"),
            secret=settings.SEND_EMAIL_HOOK_SECRET,
        )
    except WebhookVerificationError as exc:
        logger.warning("Rejected invalid email hook request: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature.",
        ) from exc

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON payload.") from exc

    user_email = (payload.get("user") or {}).get("email")
    email_data = payload.get("email_data") or {}
    action_type = email_data.get("email_action_type", "signup")
    token_hash = email_data.get("token_hash", "")
    token = email_data.get("token", "")
    redirect_to = email_data.get("redirect_to", "")

    if not user_email or not token_hash:
        raise HTTPException(status_code=400, detail="Missing user email or token_hash.")

    subject, plain_text, html_body = build_auth_email_content(
        supabase_url=settings.SUPABASE_URL,
        action_type=action_type,
        token_hash=token_hash,
        redirect_to=redirect_to,
        token=token,
    )

    try:
        email_service.send_email(
            to_email=user_email,
            subject=subject,
            plain_text=plain_text,
            html_body=html_body,
        )
    except EmailDeliveryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {"status": "sent"}
