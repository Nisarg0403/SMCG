from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings
from app.services.auth_service import AuthenticatedUser, SupabaseAuthService

bearer_scheme = HTTPBearer(auto_error=False)


def get_auth_service(settings: Settings = Depends(get_settings)) -> SupabaseAuthService:
    return SupabaseAuthService(settings=settings)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    auth_service: SupabaseAuthService = Depends(get_auth_service),
) -> AuthenticatedUser:
    """FastAPI dependency that requires a valid Supabase Bearer JWT."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return auth_service.verify_access_token(credentials.credentials)


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    auth_service: SupabaseAuthService = Depends(get_auth_service),
) -> Optional[AuthenticatedUser]:
    """Optional auth dependency for endpoints that support both guests and signed-in users."""
    if credentials is None or not credentials.credentials:
        return None
    try:
        return auth_service.verify_access_token(credentials.credentials)
    except HTTPException:
        return None


def is_user_admin(user: AuthenticatedUser, settings: Settings) -> bool:
    """Server-side admin check using verified JWT app_metadata.role or server allowlist."""
    if user.app_role == "admin":
        return True
    if user.email and user.email.strip().lower() in settings.admin_emails_list:
        return True
    return False


def get_current_admin(
    current_user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser:
    """Strict FastAPI dependency requiring verified administrator authorization."""
    if not is_user_admin(current_user, settings):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required.",
        )
    return current_user
