from typing import Optional

from app.schemas.caption import PersonalizationSettings
from app.services.prompt_service import (
    build_diversity_block,
    build_media_context_block,
    build_personalization_block,
)


def build_linkedin_prompt(
    description: Optional[str],
    has_image: bool = False,
    media_type: Optional[str] = None,
    personalization: Optional[PersonalizationSettings] = None,
    video_frame_timestamps: Optional[list[str]] = None,
) -> str:
    """Build the platform-specific prompt for LinkedIn post generation."""
    resolved_media = media_type or ("image" if has_image else "none")
    context_block = build_media_context_block(
        description=description,
        media_type=resolved_media,
        video_frame_timestamps=video_frame_timestamps,
    )
    personalization_block = build_personalization_block(personalization, platform="linkedin")
    diversity_block = build_diversity_block()

    return f"""Role: Professional LinkedIn content writer.

Task: Generate exactly three (3) unique LinkedIn posts for the supplied content.

Context Instructions:
{context_block}

{personalization_block}

LinkedIn Style & Requirements:
1. Thoughtful, credible, and meaningful voice focused on experiences, insights, or takeaways where relevant.
2. Generate approximately 3 to 5 relevant hashtags per post.
3. Avoid cheesy marketing language or fabricated achievements/qualifications.
4. Output must strictly follow the requested JSON schema with platform set to "linkedin" and exactly 3 items in "captions".

{diversity_block}
"""
