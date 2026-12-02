from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.config import Settings, get_settings
from app.core.security import get_current_admin
from app.services.admin_service import AdminService
from app.services.auth_service import AuthenticatedUser

router = APIRouter(prefix="/api/admin", tags=["Admin"])


def get_admin_service(settings: Settings = Depends(get_settings)) -> AdminService:
    return AdminService(settings=settings)


@router.get("/me")
def admin_me(
    admin_user: AuthenticatedUser = Depends(get_current_admin),
) -> dict[str, object]:
    """Confirm whether the authenticated user has administrator privileges."""
    return {"is_admin": True, "user_id": admin_user.user_id, "email": admin_user.email}


@router.get("/overview")
def admin_overview(
    range: str = Query(default="7d", pattern="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    _admin: AuthenticatedUser = Depends(get_current_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    return admin_service.get_overview(range_key=range, start_date=start_date, end_date=end_date)


@router.get("/analytics")
def admin_analytics(
    range: str = Query(default="7d", pattern="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    _admin: AuthenticatedUser = Depends(get_current_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    return admin_service.get_analytics(range_key=range, start_date=start_date, end_date=end_date)


@router.get("/users")
def admin_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, max_length=200),
    _admin: AuthenticatedUser = Depends(get_current_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    return admin_service.get_users(page=page, page_size=page_size, search=search)


@router.get("/ai-usage")
def admin_ai_usage(
    range: str = Query(default="7d", pattern="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    _admin: AuthenticatedUser = Depends(get_current_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    return admin_service.get_ai_usage(range_key=range, start_date=start_date, end_date=end_date)


@router.get("/model-performance")
def admin_model_performance(
    range: str = Query(default="7d", pattern="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    _admin: AuthenticatedUser = Depends(get_current_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    return admin_service.get_model_performance(
        range_key=range, start_date=start_date, end_date=end_date
    )


@router.get("/system-health")
def admin_system_health(
    _admin: AuthenticatedUser = Depends(get_current_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    return admin_service.get_system_health()


@router.get("/activity-logs")
def admin_activity_logs(
    range: str = Query(default="7d", pattern="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None, pattern="^(success|failed)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    _admin: AuthenticatedUser = Depends(get_current_admin),
    admin_service: AdminService = Depends(get_admin_service),
):
    return admin_service.get_activity_logs(
        range_key=range,
        start_date=start_date,
        end_date=end_date,
        status_filter=status,
        page=page,
        page_size=page_size,
    )
