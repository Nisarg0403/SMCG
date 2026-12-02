from typing import Optional

from app.schemas.caption import PersonalizationSettings
from app.services.prompt_service import (
    build_diversity_block,
    build_media_context_block,
    build_personalization_block,
)


def build_x_prompt(
    description: Optional[str],
    has_image: bool = False,
    media_type: Optional[str] = None,
    personalization: Optional[PersonalizationSettings] = None,
    video_frame_timestamps: Optional[list[str]] = None,
) -> str:
    """Build the platform-specific prompt for X (Twitter) post generation."""
    resolved_media = media_type or ("image" if has_image else "none")
    context_block = build_media_context_block(
        description=description,
        media_type=resolved_media,
        video_frame_timestamps=video_frame_timestamps,
    )
    personalization_block = build_personalization_block(personalization, platform="x")
    diversity_block = build_diversity_block()

    return f"""Role: Professional X (Twitter) content writer.

Task: Generate exactly three (3) unique X posts for the supplied content.

Context Instructions:
{context_block}

{personalization_block}

X (Twitter) Style & Requirements:
1. Concise, punchy, and impactful language with zero filler.
2. Strictly target 280 characters or fewer TOTAL including hashtags for each post.
3. Generate approximately 1 to 2 relevant hashtags per post.
4. Output must strictly follow the requested JSON schema with platform set to "x" and exactly 3 items in "captions".

{diversity_block}
"""
