from typing import Optional
from pydantic import BaseModel

from app.schemas.caption import (
    AudienceType,
    CaptionLengthType,
    EmojiPreferenceType,
    LanguageType,
    ToneType,
)


class UserPreferencesSchema(BaseModel):
    default_tone: ToneType = "casual"
    default_language: LanguageType = "english"
    default_audience: AudienceType = "general"
    emoji_preference: EmojiPreferenceType = "auto"
    caption_length: CaptionLengthType = "medium"
    updated_at: Optional[str] = None


class UpdateUserPreferencesRequest(BaseModel):
    default_tone: ToneType = "casual"
    default_language: LanguageType = "english"
    default_audience: AudienceType = "general"
    emoji_preference: EmojiPreferenceType = "auto"
    caption_length: CaptionLengthType = "medium"
