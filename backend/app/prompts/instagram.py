from typing import Optional

from app.schemas.caption import PersonalizationSettings
from app.services.prompt_service import (
    build_diversity_block,
    build_media_context_block,
    build_personalization_block,
)


def build_instagram_prompt(
    description: Optional[str],
    has_image: bool = False,
    media_type: Optional[str] = None,
    personalization: Optional[PersonalizationSettings] = None,
    video_frame_timestamps: Optional[list[str]] = None,
) -> str:
    """Build the platform-specific prompt for Instagram caption generation."""
    resolved_media = media_type or ("image" if has_image else "none")
    context_block = build_media_context_block(
        description=description,
        media_type=resolved_media,
        video_frame_timestamps=video_frame_timestamps,
    )
    personalization_block = build_personalization_block(personalization, platform="instagram")
    diversity_block = build_diversity_block()

    return f"""Role: Professional Instagram content writer.

Task: Generate exactly three (3) unique Instagram captions for the supplied content.

Context Instructions:
{context_block}

{personalization_block}

Instagram Style & Requirements:
1. Engaging, natural, and relatable voice tailored for Instagram feeds/reels.
2. Generate approximately 5 to 8 relevant hashtags per caption matching the content and language.
3. Capture the visual mood and story of the supplied media/description.
4. Output must strictly follow the requested JSON schema with platform set to "instagram" and exactly 3 items in "captions".

{diversity_block}
"""
