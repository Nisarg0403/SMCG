from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.services.auth_service import AuthenticatedUser
from app.services.usage_service import UsageService

router = APIRouter(prefix="/api", tags=["Usage"])


def get_usage_service(settings: Settings = Depends(get_settings)) -> UsageService:
    return UsageService(settings=settings)


@router.get("/usage")
def get_usage(
    current_user: AuthenticatedUser = Depends(get_current_user),
    usage_service: UsageService = Depends(get_usage_service),
) -> dict[str, int]:
    """Return daily generation usage and configured quota for the authenticated user."""
    return usage_service.get_user_usage_summary(current_user.user_id)
