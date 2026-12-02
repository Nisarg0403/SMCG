from enum import Enum
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class PlatformEnum(str, Enum):
    instagram = "instagram"
    linkedin = "linkedin"
    x = "x"


class InputModeEnum(str, Enum):
    text = "text"
    image = "image"
    image_description = "image_description"
    video = "video"
    video_description = "video_description"


ToneType = Literal[
    "casual",
    "funny",
    "witty",
    "aesthetic",
    "emotional",
    "inspirational",
    "professional",
    "storytelling",
    "bold",
    "minimalist",
]

LanguageType = Literal["english", "hindi", "gujarati", "hinglish"]

AudienceType = Literal[
    "general",
    "friends_family",
    "professionals",
    "customers",
    "students",
    "content_creators",
    "travel_enthusiasts",
]

EmojiPreferenceType = Literal["auto", "yes", "no"]
CaptionLengthType = Literal["short", "medium", "detailed"]


class PersonalizationSettings(BaseModel):
    tone: ToneType = "casual"
    language: LanguageType = "english"
    audience: AudienceType = "general"
    emoji_preference: EmojiPreferenceType = "auto"
    caption_length: CaptionLengthType = "medium"
    cta: Optional[str] = Field(default=None, max_length=200)

    @field_validator("cta")
    @classmethod
    def clean_cta(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned if cleaned else None


class CaptionItem(BaseModel):
    caption: str = Field(..., min_length=1, description="The generated social media caption text.")
    hashtags: list[str] = Field(default_factory=list, description="Relevant hashtags for the caption.")

    @field_validator("caption")
    @classmethod
    def caption_must_not_be_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Caption must not be empty or whitespace.")
        return cleaned

    @field_validator("hashtags")
    @classmethod
    def normalize_hashtags(cls, v: list[str]) -> list[str]:
        normalized: list[str] = []
        seen: set[str] = set()
        for tag in v:
            cleaned = tag.strip()
            if not cleaned:
                continue
            if not cleaned.startswith("#"):
                cleaned = f"#{cleaned}"
            cleaned = "#" + "".join(cleaned.lstrip("#").split())
            if len(cleaned) > 1 and cleaned.lower() not in seen:
                seen.add(cleaned.lower())
                normalized.append(cleaned)
        return normalized


class PlatformCaptionsResponse(BaseModel):
    """Structured schema expected from OpenRouter for a single platform."""

    platform: PlatformEnum
    captions: list[CaptionItem] = Field(..., min_length=3, max_length=3)

    @model_validator(mode="after")
    def validate_three_unique_captions(self) -> "PlatformCaptionsResponse":
        if len(self.captions) != 3:
            raise ValueError("Exactly 3 captions are required per platform.")
        normalized_texts = [item.caption.strip().lower() for item in self.captions]
        if len(set(normalized_texts)) != 3:
            raise ValueError("Captions within the same platform must be unique.")
        return self


class PlatformResult(BaseModel):
    platform: PlatformEnum
    status: Literal["success", "failed"]
    captions: list[CaptionItem] = Field(default_factory=list)
    error: Optional[str] = None
    model_used: Optional[str] = None
    attempts: list[dict[str, Any]] = Field(default_factory=list, exclude=True)


class GenerateCaptionsResponse(BaseModel):
    status: Literal["success", "partial_success", "failed"]
    input_mode: InputModeEnum
    media_type: Literal["none", "image", "video"] = "none"
    media_summary: Optional[str] = None
    video_processing_mode: Optional[Literal["native", "ffmpeg_frames"]] = None
    generation_settings: PersonalizationSettings = Field(default_factory=PersonalizationSettings)
    model_name: str
    results: dict[str, PlatformResult]
    message: Optional[str] = None


class SaveGenerationRequest(BaseModel):
    input_mode: InputModeEnum
    description: Optional[str] = Field(default=None, max_length=2000)
    platforms: list[PlatformEnum] = Field(..., min_length=1)
    generated_results: dict[str, PlatformResult]
    model_name: str = Field(..., min_length=1)
    media_type: Literal["none", "image", "video"] = "none"
    media_summary: Optional[str] = Field(default=None, max_length=1000)
    generation_settings: PersonalizationSettings = Field(default_factory=PersonalizationSettings)

    @field_validator("input_mode", mode="before")
    @classmethod
    def normalize_legacy_input_mode(cls, v: object) -> object:
        if v == "image_text":
            return "image_description"
        return v

    @model_validator(mode="after")
    def validate_has_successful_result(self) -> "SaveGenerationRequest":
        if not self.generated_results:
            raise ValueError("generated_results cannot be empty.")
        has_success = any(
            res.status == "success" and len(res.captions) == 3
            for res in self.generated_results.values()
        )
        if not has_success:
            raise ValueError("At least one platform must have 3 successfully generated captions to save.")
        return self


class SaveGenerationResponse(BaseModel):
    status: Literal["saved"]
    id: str
    created_at: Optional[str] = None
    message: str
