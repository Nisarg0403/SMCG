from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.schemas.generation import (
    FavoriteCaptionItem,
    PaginatedFavoritesResponse,
    SaveFavoriteRequest,
)
from app.services.auth_service import AuthenticatedUser
from app.services.supabase_service import SupabaseService, SupabaseServiceError

router = APIRouter(prefix="/api/favorites", tags=["Favorites"])


def get_supabase_service(settings: Settings = Depends(get_settings)) -> SupabaseService:
    return SupabaseService(settings=settings)


@router.post("", response_model=FavoriteCaptionItem, status_code=201)
def save_favorite(
    payload: SaveFavoriteRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase_service: SupabaseService = Depends(get_supabase_service),
) -> FavoriteCaptionItem:
    """Save an individual caption to the authenticated user's favorites."""
    try:
        return supabase_service.save_favorite(
            payload=payload,
            user_id=current_user.user_id,
            access_token=current_user.access_token,
        )
    except SupabaseServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("", response_model=PaginatedFavoritesResponse)
def list_favorites(
    platform: Optional[str] = Query(default=None, pattern="^(instagram|linkedin|x)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=50),
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase_service: SupabaseService = Depends(get_supabase_service),
) -> PaginatedFavoritesResponse:
    """Retrieve paginated saved captions belonging to the authenticated user."""
    try:
        return supabase_service.list_favorites(
            user_id=current_user.user_id,
            access_token=current_user.access_token,
            platform=platform,
            page=page,
            page_size=page_size,
        )
    except SupabaseServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.delete("/{caption_id}", status_code=204)
def delete_favorite(
    caption_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase_service: SupabaseService = Depends(get_supabase_service),
) -> None:
    """Remove a saved caption owned by the authenticated user."""
    try:
        supabase_service.delete_favorite(
            caption_id=caption_id,
            user_id=current_user.user_id,
            access_token=current_user.access_token,
        )
    except SupabaseServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
