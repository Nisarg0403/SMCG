import json
import time
import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.security import get_optional_user
from app.schemas.caption import (
    GenerateCaptionsResponse,
    InputModeEnum,
    PersonalizationSettings,
    PlatformEnum,
)
from app.services.ai_usage_service import AIUsageService
from app.services.auth_service import AuthenticatedUser
from app.services.image_service import ImageValidationError, validate_and_process_image
from app.services.llm_service import OpenRouterCaptionService
from app.services.usage_service import UsageService
from app.services.video_service import VideoValidationError, validate_video_upload

router = APIRouter(prefix="/api", tags=["Captions"])

MAX_DESCRIPTION_LENGTH = 2000


def get_llm_service(settings: Settings = Depends(get_settings)) -> OpenRouterCaptionService:
    return OpenRouterCaptionService(settings=settings)


def get_usage_service(settings: Settings = Depends(get_settings)) -> UsageService:
    return UsageService(settings=settings)


def get_ai_usage_service(settings: Settings = Depends(get_settings)) -> AIUsageService:
    return AIUsageService(settings=settings)


def _parse_platforms(raw_platforms: list[str]) -> list[PlatformEnum]:
    """Parse platform values from repeated form fields, comma-separated strings, or JSON array."""
    tokens: list[str] = []
    for item in raw_platforms:
        stripped = item.strip()
        if not stripped:
            continue
        if stripped.startswith("["):
            try:
                decoded = json.loads(stripped)
                if isinstance(decoded, list):
                    tokens.extend(str(x).strip().lower() for x in decoded)
                    continue
            except json.JSONDecodeError:
                pass
        tokens.extend(part.strip().lower() for part in stripped.split(",") if part.strip())

    if not tokens:
        raise HTTPException(
            status_code=400,
            detail="At least one platform must be selected (instagram, linkedin, x).",
        )

    parsed: list[PlatformEnum] = []
    seen: set[PlatformEnum] = set()
    for token in tokens:
        try:
            platform = PlatformEnum(token)
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid platform '{token}'. Allowed platforms: instagram, linkedin, x.",
            ) from exc
        if platform not in seen:
            seen.add(platform)
            parsed.append(platform)
    return parsed


@router.post("/generate", response_model=GenerateCaptionsResponse)
async def generate_captions(
    request: Request,
    platforms: Annotated[list[str], Form(...)],
    description: Annotated[Optional[str], Form()] = None,
    image: Annotated[Optional[UploadFile], File()] = None,
    video: Annotated[Optional[UploadFile], File()] = None,
    tone: Annotated[str, Form()] = "casual",
    language: Annotated[str, Form()] = "english",
    audience: Annotated[str, Form()] = "general",
    emoji_preference: Annotated[str, Form()] = "auto",
    caption_length: Annotated[str, Form()] = "medium",
    cta: Annotated[Optional[str], Form()] = None,
    settings: Settings = Depends(get_settings),
    llm_service: OpenRouterCaptionService = Depends(get_llm_service),
    usage_service: UsageService = Depends(get_usage_service),
    ai_usage_service: AIUsageService = Depends(get_ai_usage_service),
    current_user: Optional[AuthenticatedUser] = Depends(get_optional_user),
) -> GenerateCaptionsResponse:
    """Generate 3 unique captions and hashtags per selected platform from text, image, or video."""
    started_at = time.monotonic()
    client_ip = request.client.host if request.client else None
    user_id = current_user.user_id if current_user else None

    usage_service.check_rate_limit_and_quota(user_id=user_id, client_ip=client_ip)
    parsed_platforms = _parse_platforms(platforms)

    try:
        personalization = PersonalizationSettings(
            tone=tone.strip().lower(),
            language=language.strip().lower(),
            audience=audience.strip().lower(),
            emoji_preference=emoji_preference.strip().lower(),
            caption_length=caption_length.strip().lower(),
            cta=cta,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid personalization settings: {exc.errors()[0]['msg']}") from exc

    clean_description = description.strip() if description and description.strip() else None
    if clean_description and len(clean_description) > MAX_DESCRIPTION_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Description must not exceed {MAX_DESCRIPTION_LENGTH} characters.",
        )

    has_image = image is not None and bool(image.filename or image.content_type)
    has_video = video is not None and bool(video.filename or video.content_type)

    if has_image and has_video:
        raise HTTPException(
            status_code=400,
            detail="Please upload either an image or a video, not both at the same time.",
        )

    if not clean_description and not has_image and not has_video:
        raise HTTPException(
            status_code=400,
            detail="Please provide a text description, an image, a video, or a combination.",
        )

    video_processing_mode = None
    media_summary = None

    if has_video and video is not None:
        raw_video_bytes = await video.read()
        try:
            video_meta = validate_video_upload(
                raw_bytes=raw_video_bytes,
                filename=video.filename,
                content_type=video.content_type,
                max_size_bytes=settings.max_video_size_bytes,
                max_duration_seconds=settings.MAX_VIDEO_DURATION_SECONDS,
            )
        except VideoValidationError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

        input_mode = InputModeEnum.video_description if clean_description else InputModeEnum.video
        media_type = "video"
        media_summary = (
            f"{video_meta.container_format.upper()} video ({video_meta.duration_seconds:.1f}s"
            + (f", {video_meta.width}x{video_meta.height}" if video_meta.width and video_meta.height else "")
            + ")"
        )

        results, video_processing_mode = await llm_service.generate_for_video(
            platforms=parsed_platforms,
            description=clean_description,
            video_bytes=raw_video_bytes,
            video_metadata=video_meta,
            personalization=personalization,
        )
    else:
        processed_bytes: Optional[bytes] = None
        processed_mime: Optional[str] = None

        if has_image and image is not None:
            raw_bytes = await image.read()
            try:
                processed_bytes, processed_mime = validate_and_process_image(
                    raw_bytes=raw_bytes,
                    filename=image.filename,
                    content_type=image.content_type,
                    max_size_bytes=settings.max_image_size_bytes,
                )
            except ImageValidationError as exc:
                raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

        if clean_description and processed_bytes is not None:
            input_mode = InputModeEnum.image_description
            media_type = "image"
        elif processed_bytes is not None:
            input_mode = InputModeEnum.image
            media_type = "image"
        else:
            input_mode = InputModeEnum.text
            media_type = "none"

        results = await llm_service.generate_all_platforms(
            platforms=parsed_platforms,
            description=clean_description,
            image_bytes=processed_bytes,
            image_mime_type=processed_mime,
            personalization=personalization,
        )

    duration_ms = int((time.monotonic() - started_at) * 1000)
    req_corr_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:12]
    all_attempts = []
    for r in results.values():
        all_attempts.extend(getattr(r, "attempts", []) or [])
    ai_usage_service.log_attempts(
        request_id=req_corr_id,
        user_id=user_id,
        input_type=input_mode.value,
        attempts=all_attempts,
    )

    success_count = sum(1 for r in results.values() if r.status == "success")
    if success_count == 0:
        first_error = next(
            (r.error for r in results.values() if r.error),
            "Failed to generate captions for all selected platforms.",
        )
        usage_service.record_generation(
            user_id=user_id,
            client_ip=client_ip,
            model_name=settings.OPENROUTER_MODEL,
            input_mode=input_mode.value,
            platforms=[p.value for p in parsed_platforms],
            gen_status="failed",
            duration_ms=duration_ms,
            error_category="llm_generation_failed",
        )
        raise HTTPException(status_code=502, detail=first_error)

    if success_count < len(results):
        status = "partial_success"
        message = (
            f"Generated captions for {success_count} of {len(results)} platforms. "
            "Some platforms encountered an error."
        )
    else:
        status = "success"
        message = "Captions generated successfully."

    actual_model_used = next(
        (r.model_used for r in results.values() if r.status == "success" and r.model_used),
        settings.OPENROUTER_MODEL,
    )
    usage_service.record_generation(
        user_id=user_id,
        client_ip=client_ip,
        model_name=actual_model_used,
        input_mode=input_mode.value,
        platforms=[p.value for p in parsed_platforms],
        gen_status=status,
        duration_ms=duration_ms,
    )

    return GenerateCaptionsResponse(
        status=status,
        input_mode=input_mode,
        media_type=media_type,
        media_summary=media_summary,
        video_processing_mode=video_processing_mode,
        generation_settings=personalization,
        model_name=actual_model_used,
        results=results,
        message=message,
    )
