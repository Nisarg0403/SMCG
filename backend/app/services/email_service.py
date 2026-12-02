import base64
import hashlib
import hmac
import logging
import smtplib
import time
from email.message import EmailMessage
from typing import Optional
from urllib.parse import quote

import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

MAX_WEBHOOK_AGE_SECONDS = 300


class WebhookVerificationError(Exception):
    """Raised when a Supabase Standard Webhooks signature is invalid."""


class EmailDeliveryError(Exception):
    """Raised when sending an email fails."""


def verify_standard_webhook(
    raw_body: bytes,
    webhook_id: Optional[str],
    webhook_timestamp: Optional[str],
    webhook_signature: Optional[str],
    secret: str,
) -> None:
    """Verify Supabase Auth Standard Webhooks HMAC-SHA256 signature."""
    if not secret:
        raise WebhookVerificationError("SEND_EMAIL_HOOK_SECRET is not configured.")
    if not webhook_id or not webhook_timestamp or not webhook_signature:
        raise WebhookVerificationError("Missing Standard Webhooks headers.")

    try:
        ts_int = int(webhook_timestamp)
    except ValueError as exc:
        raise WebhookVerificationError("Invalid webhook-timestamp header.") from exc

    if abs(time.time() - ts_int) > MAX_WEBHOOK_AGE_SECONDS:
        raise WebhookVerificationError("Webhook timestamp is outside tolerance window.")

    cleaned_secret = secret.strip()
    for prefix in ("v1,whsec_", "whsec_"):
        if cleaned_secret.startswith(prefix):
            cleaned_secret = cleaned_secret[len(prefix):]
            break

    try:
        key_bytes = base64.b64decode(cleaned_secret)
    except Exception as exc:
        raise WebhookVerificationError("Invalid webhook secret encoding.") from exc

    signed_payload = f"{webhook_id}.{webhook_timestamp}.".encode("utf-8") + raw_body
    expected_sig = base64.b64encode(
        hmac.new(key_bytes, signed_payload, hashlib.sha256).digest()
    ).decode("utf-8")

    # webhook-signature may contain space-separated entries like "v1,<b64> v1,<b64>"
    for part in webhook_signature.split():
        if part.startswith("v1,"):
            candidate = part[3:]
            if hmac.compare_digest(candidate, expected_sig):
                return

    raise WebhookVerificationError("Webhook signature mismatch.")


def build_auth_email_content(
    supabase_url: str,
    action_type: str,
    token_hash: str,
    redirect_to: str,
    token: str = "",
) -> tuple[str, str, str]:
    """Return (subject, plain_text, html_body) for a Supabase Auth email action."""
    encoded_redirect = quote(redirect_to or "", safe="")
    verify_url = (
        f"{supabase_url.rstrip('/')}/auth/v1/verify"
        f"?token={quote(token_hash, safe='')}&type={quote(action_type, safe='')}"
    )
    if encoded_redirect:
        verify_url += f"&redirect_to={encoded_redirect}"

    action_titles = {
        "signup": ("Confirm your CaptionCraft AI account", "Confirm Email", "Thanks for signing up! Click below to verify your email address."),
        "recovery": ("Reset your CaptionCraft AI password", "Reset Password", "Click below to choose a new password for your account."),
        "magiclink": ("Your CaptionCraft AI sign-in link", "Sign In", "Click below to sign in to your account."),
        "email_change": ("Confirm your new email address", "Confirm Email Change", "Click below to confirm your updated email address."),
        "invite": ("You've been invited to CaptionCraft AI", "Accept Invitation", "Click below to accept your invitation and set up your account."),
    }
    subject, cta_label, intro = action_titles.get(
        action_type,
        ("CaptionCraft AI Account Notification", "Continue", "Click below to continue."),
    )

    plain_text = (
        f"{subject}\n\n"
        f"{intro}\n\n"
        f"{verify_url}\n"
        + (f"\nVerification code: {token}\n" if token else "")
        + "\nIf you did not request this, you can safely ignore this email."
    )

    html_body = f"""<!doctype html>
<html>
  <body style="background:#121212;color:#f4f4f5;font-family:Arial,sans-serif;padding:32px;">
    <div style="max-width:520px;margin:0 auto;background:#1a1a1f;border:1px solid #2c2c35;border-radius:16px;padding:28px;">
      <h2 style="margin:0 0 12px;color:#ffffff;font-size:20px;">{subject}</h2>
      <p style="margin:0 0 22px;color:#a1a1aa;font-size:14px;line-height:1.6;">{intro}</p>
      <a href="{verify_url}" style="display:inline-block;background:linear-gradient(90deg,#7c3aed,#c026d3);color:#ffffff;text-decoration:none;font-weight:600;font-size:14px;padding:12px 22px;border-radius:10px;">
        {cta_label}
      </a>
      {f'<p style="margin:20px 0 0;color:#a1a1aa;font-size:13px;">Or enter code: <strong style="color:#ffffff;">{token}</strong></p>' if token else ''}
      <p style="margin:24px 0 0;color:#71717a;font-size:12px;">If you did not request this email, you can safely ignore it.</p>
    </div>
  </body>
</html>"""
    return subject, plain_text, html_body


class EmailService:
    """Sends transactional and auth emails via Resend HTTP API or SMTP."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()

    def send_email(
        self,
        to_email: str,
        subject: str,
        plain_text: str,
        html_body: str,
    ) -> None:
        if self.settings.RESEND_API_KEY:
            self._send_via_resend(to_email, subject, plain_text, html_body)
            return

        if self.settings.SMTP_USER and self.settings.SMTP_PASSWORD:
            self._send_via_smtp(to_email, subject, plain_text, html_body)
            return

        raise EmailDeliveryError(
            "No email provider configured. Set RESEND_API_KEY or SMTP_USER/SMTP_PASSWORD."
        )

    def _send_via_resend(
        self,
        to_email: str,
        subject: str,
        plain_text: str,
        html_body: str,
    ) -> None:
        from_addr = self.settings.RESEND_FROM_EMAIL or "onboarding@resend.dev"
        resp = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {self.settings.RESEND_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "from": from_addr,
                "to": [to_email],
                "subject": subject,
                "text": plain_text,
                "html": html_body,
            },
            timeout=15,
        )
        if resp.status_code >= 400:
            logger.error("Resend API error status=%s", resp.status_code)
            raise EmailDeliveryError("Failed to send email via Resend.")

    def _send_via_smtp(
        self,
        to_email: str,
        subject: str,
        plain_text: str,
        html_body: str,
    ) -> None:
        from_addr = self.settings.SMTP_FROM_EMAIL or self.settings.SMTP_USER
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = from_addr
        msg["To"] = to_email
        msg.set_content(plain_text)
        msg.add_alternative(html_body, subtype="html")

        try:
            with smtplib.SMTP(self.settings.SMTP_HOST, self.settings.SMTP_PORT, timeout=15) as server:
                server.starttls()
                server.login(self.settings.SMTP_USER, self.settings.SMTP_PASSWORD)
                server.send_message(msg)
        except Exception as exc:
            logger.error("SMTP delivery failed: %s", type(exc).__name__)
            raise EmailDeliveryError("Failed to send email via SMTP.") from exc
