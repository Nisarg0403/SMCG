import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.services.auth_service import AuthenticatedUser
from app.services.supabase_service import SupabaseService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Account"])


def get_supabase_service(settings: Settings = Depends(get_settings)) -> SupabaseService:
    return SupabaseService(settings=settings)


@router.delete("/account", status_code=200)
def delete_account(
    current_user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    supabase_service: SupabaseService = Depends(get_supabase_service),
) -> dict[str, str]:
    """
    Delete all application data for the authenticated user and remove their
    Supabase Auth account when administrative credentials are configured.
    """
    user_id = current_user.user_id

    try:
        client = supabase_service._get_client(access_token=current_user.access_token)
        client.table("saved_captions").delete().eq("user_id", user_id).execute()
        client.table("user_preferences").delete().eq("user_id", user_id).execute()
        client.table("caption_generations").delete().eq("user_id", user_id).execute()
    except Exception as exc:
        logger.error("Failed deleting user data for account removal: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to delete account data. Please try again.",
        ) from exc

    # Remove auth user via admin client if secret key is available
    if settings.SUPABASE_SECRET_KEY and settings.SUPABASE_URL:
        try:
            admin_client = supabase_service._get_client(access_token=None)
            admin_client.auth.admin.delete_user(user_id)
        except Exception as exc:
            logger.warning("Auth user admin deletion skipped/failed: %s", type(exc).__name__)

    return {"status": "deleted", "message": "Your account data has been permanently deleted."}
