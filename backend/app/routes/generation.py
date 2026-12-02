from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.schemas.caption import SaveGenerationRequest, SaveGenerationResponse
from app.services.auth_service import AuthenticatedUser
from app.services.supabase_service import SupabaseService, SupabaseServiceError

router = APIRouter(prefix="/api", tags=["Generations"])


def get_supabase_service(settings: Settings = Depends(get_settings)) -> SupabaseService:
    return SupabaseService(settings=settings)


@router.post("/generations", response_model=SaveGenerationResponse, status_code=201)
def save_generation(
    payload: SaveGenerationRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    supabase_service: SupabaseService = Depends(get_supabase_service),
) -> SaveGenerationResponse:
    """Persist an authenticated user's caption generation result to Supabase PostgreSQL."""
    try:
        return supabase_service.save_generation(
            payload=payload,
            user_id=current_user.user_id,
            access_token=current_user.access_token,
        )
    except SupabaseServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
