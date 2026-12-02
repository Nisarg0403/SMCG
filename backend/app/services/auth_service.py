import logging
from dataclasses import dataclass
from typing import Any, Optional

from fastapi import HTTPException, status
from supabase import Client, create_client

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


@dataclass
class AuthenticatedUser:
    user_id: str
    email: Optional[str]
    access_token: str
    app_role: Optional[str] = None


def _extract_claims_dict(claims_response: Any) -> Optional[dict[str, Any]]:
    """Normalize get_claims() output across supabase-py / supabase-auth versions."""
    if claims_response is None:
        return None
    if isinstance(claims_response, dict):
        nested = claims_response.get("claims")
        if isinstance(nested, dict):
            return nested
        if "sub" in claims_response:
            return claims_response
        return None

    nested = getattr(claims_response, "claims", None)
    if isinstance(nested, dict):
        return nested
    if hasattr(nested, "model_dump"):
        return nested.model_dump()
    if hasattr(claims_response, "model_dump"):
        dumped = claims_response.model_dump()
        if isinstance(dumped.get("claims"), dict):
            return dumped["claims"]
        if "sub" in dumped:
            return dumped
    return None


class SupabaseAuthService:
    """Verifies Supabase JWT access tokens via get_claims() with get_user() fallback."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        client: Optional[Client] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._client = client

    def _get_auth_client(self) -> Client:
        if self._client is not None:
            return self._client
        key = self.settings.SUPABASE_PUBLISHABLE_KEY or self.settings.SUPABASE_SECRET_KEY
        if not self.settings.SUPABASE_URL or not key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase authentication is not configured on the server.",
            )
        self._client = create_client(self.settings.SUPABASE_URL, key)
        return self._client

    def verify_access_token(self, token: str) -> AuthenticatedUser:
        if not token or not token.strip():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing authentication token.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        clean_token = token.strip()
        client = self._get_auth_client()

        try:
            claims_response = client.auth.get_claims(jwt=clean_token)
            claims = _extract_claims_dict(claims_response)
            if claims and claims.get("sub"):
                app_meta = claims.get("app_metadata") or {}
                return AuthenticatedUser(
                    user_id=str(claims["sub"]),
                    email=claims.get("email"),
                    access_token=clean_token,
                    app_role=app_meta.get("role") if isinstance(app_meta, dict) else None,
                )
        except Exception as exc:
            logger.warning("Supabase get_claims failed (%s); trying get_user fallback.", type(exc).__name__)

        # Fallback: verify token directly with Supabase Auth server
        try:
            user_response = client.auth.get_user(clean_token)
            user_obj = getattr(user_response, "user", None)
            user_id = getattr(user_obj, "id", None)
            if user_id:
                app_meta = getattr(user_obj, "app_metadata", None) or {}
                return AuthenticatedUser(
                    user_id=str(user_id),
                    email=getattr(user_obj, "email", None),
                    access_token=clean_token,
                    app_role=app_meta.get("role") if isinstance(app_meta, dict) else None,
                )
        except Exception as exc:
            logger.warning("Supabase get_user verification failed: %s", type(exc).__name__)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
