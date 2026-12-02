import logging
from dataclasses import dataclass
from typing import Optional

from fastapi import HTTPException, status
from supabase import Client, create_client

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


@dataclass
class AuthenticatedUser:
    user_id: str
    email: Optional[str]
    access_token: str


class SupabaseAuthService:
    """Verifies Supabase JWT access tokens using Supabase's local JWKS get_claims()."""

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

        client = self._get_auth_client()
        try:
            claims_response = client.auth.get_claims(jwt=token.strip())
        except Exception as exc:
            logger.warning("Supabase JWT verification failed: %s", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

        if isinstance(claims_response, dict):
            claims = claims_response.get("claims")
        else:
            claims = getattr(claims_response, "claims", None)
        if not claims or not isinstance(claims, dict):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token claims.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user_id = claims.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication token missing user subject.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return AuthenticatedUser(
            user_id=str(user_id),
            email=claims.get("email"),
            access_token=token.strip(),
        )
