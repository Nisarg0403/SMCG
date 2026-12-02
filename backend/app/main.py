import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.routes.account import router as account_router
from app.routes.admin import router as admin_router
from app.routes.caption import router as caption_router
from app.routes.email_hook import router as email_hook_router
from app.routes.favorites import router as favorites_router
from app.routes.generation import router as generation_router
from app.routes.history import router as history_router
from app.routes.preferences import router as preferences_router
from app.routes.usage import router as usage_router
from app.services.video_service import FFmpegUnavailableError, get_ffmpeg_binary

settings = get_settings()
configure_logging(settings.ENVIRONMENT)
logger = logging.getLogger("smcg.api")

app = FastAPI(
    title="Social Media Caption Generator API",
    description="Multimodal AI backend for text, image, and video caption generation.",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_observability_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:12]
    started = time.monotonic()
    try:
        response = await call_next(request)
    except Exception as exc:
        duration_ms = int((time.monotonic() - started) * 1000)
        logger.error(
            "Unhandled request error",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": 500,
                "duration_ms": duration_ms,
                "error_category": type(exc).__name__,
            },
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred."},
            headers={"X-Request-ID": request_id},
        )

    duration_ms = int((time.monotonic() - started) * 1000)
    response.headers["X-Request-ID"] = request_id
    if request.url.path != "/api/health":
        logger.info(
            "Request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
    return response


app.include_router(caption_router)
app.include_router(generation_router)
app.include_router(history_router)
app.include_router(favorites_router)
app.include_router(preferences_router)
app.include_router(usage_router)
app.include_router(account_router)
app.include_router(email_hook_router)
app.include_router(admin_router)


@app.get("/api/health", tags=["Health"])
def health_check() -> dict[str, object]:
    """Return basic backend availability."""
    current_settings = get_settings()
    return {
        "status": "ok",
        "service": "social-media-caption-generator",
        "version": "3.0.0",
        "environment": current_settings.ENVIRONMENT,
        "llm_provider": current_settings.LLM_PROVIDER,
        "llm_configured": bool(current_settings.OPENROUTER_API_KEY),
        "supabase_configured": bool(
            current_settings.SUPABASE_URL
            and (current_settings.SUPABASE_SECRET_KEY or current_settings.SUPABASE_PUBLISHABLE_KEY)
        ),
        "auth_configured": bool(
            current_settings.SUPABASE_URL
            and (current_settings.SUPABASE_PUBLISHABLE_KEY or current_settings.SUPABASE_SECRET_KEY)
        ),
        "model": current_settings.OPENROUTER_MODEL,
        "backup_model": current_settings.BACKUP_MODEL,
    }


@app.get("/api/ready", tags=["Health"])
def readiness_check() -> JSONResponse:
    """Verify required service readiness without exposing secrets or calling paid APIs."""
    current_settings = get_settings()
    ffmpeg_ready = True
    try:
        get_ffmpeg_binary()
    except FFmpegUnavailableError:
        ffmpeg_ready = False

    checks = {
        "llm_configured": bool(current_settings.OPENROUTER_API_KEY),
        "supabase_configured": bool(
            current_settings.SUPABASE_URL
            and (current_settings.SUPABASE_SECRET_KEY or current_settings.SUPABASE_PUBLISHABLE_KEY)
        ),
        "ffmpeg_available": ffmpeg_ready,
    }
    all_ready = checks["llm_configured"] and checks["supabase_configured"]
    return JSONResponse(
        status_code=200 if all_ready else 503,
        content={
            "status": "ready" if all_ready else "degraded",
            "checks": checks,
        },
    )
