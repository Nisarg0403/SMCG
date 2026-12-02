from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.schemas.preferences import (
    UpdateUserPreferencesRequest,
    UserPreferencesSchema,
)
from app.services.auth_service import AuthenticatedUser
from app.services.supabase_service import SupabaseService, SupabaseServiceError

router = APIRouter(prefix="/api/preferences", tags=["Preferences"])


def get_supabase_service(settings: Settings = Depends(get_settings)) -> SupabaseService:
    return SupabaseService(settings=settings)


@router.get("", response_model=UserPreferencesSchema)
def get_preferences(
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase_service: SupabaseService = Depends(get_supabase_service),
) -> UserPreferencesSchema:
    """Retrieve default personalization preferences for the authenticated user."""
    try:
        return supabase_service.get_preferences(
            user_id=current_user.user_id,
            access_token=current_user.access_token,
        )
    except SupabaseServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.put("", response_model=UserPreferencesSchema)
def update_preferences(
    payload: UpdateUserPreferencesRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase_service: SupabaseService = Depends(get_supabase_service),
) -> UserPreferencesSchema:
    """Create or update default personalization preferences for the authenticated user."""
    try:
        return supabase_service.upsert_preferences(
            payload=payload,
            user_id=current_user.user_id,
            access_token=current_user.access_token,
        )
    except SupabaseServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
