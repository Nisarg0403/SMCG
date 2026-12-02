from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.schemas.generation import GenerationHistoryItem, PaginatedHistoryResponse
from app.services.auth_service import AuthenticatedUser
from app.services.supabase_service import SupabaseService, SupabaseServiceError

router = APIRouter(prefix="/api/history", tags=["History"])


def get_supabase_service(settings: Settings = Depends(get_settings)) -> SupabaseService:
    return SupabaseService(settings=settings)


@router.get("", response_model=PaginatedHistoryResponse)
def list_history(
    platform: Optional[str] = Query(default=None, pattern="^(instagram|linkedin|x)$"),
    input_mode: Optional[str] = Query(
        default=None,
        pattern="^(text|image|image_description|video|video_description)$",
    ),
    search: Optional[str] = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase_service: SupabaseService = Depends(get_supabase_service),
) -> PaginatedHistoryResponse:
    """Retrieve paginated generation history belonging to the authenticated user."""
    try:
        return supabase_service.list_history(
            user_id=current_user.user_id,
            access_token=current_user.access_token,
            platform=platform,
            input_mode=input_mode,
            search=search,
            page=page,
            page_size=page_size,
        )
    except SupabaseServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/{generation_id}", response_model=GenerationHistoryItem)
def get_history_item(
    generation_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase_service: SupabaseService = Depends(get_supabase_service),
) -> GenerationHistoryItem:
    """Retrieve a single generation record owned by the authenticated user."""
    try:
        return supabase_service.get_history_item(
            generation_id=generation_id,
            user_id=current_user.user_id,
            access_token=current_user.access_token,
        )
    except SupabaseServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.delete("/{generation_id}", status_code=204)
def delete_history_item(
    generation_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase_service: SupabaseService = Depends(get_supabase_service),
) -> None:
    """Delete a generation record owned by the authenticated user."""
    try:
        supabase_service.delete_history_item(
            generation_id=generation_id,
            user_id=current_user.user_id,
            access_token=current_user.access_token,
        )
    except SupabaseServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
