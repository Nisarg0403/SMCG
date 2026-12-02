from typing import Any, Optional
from pydantic import BaseModel, Field

from app.schemas.caption import PlatformEnum


class GenerationHistoryItem(BaseModel):
    id: str
    user_id: Optional[str] = None
    input_mode: str
    description: Optional[str] = None
    platforms: list[str]
    generated_results: dict[str, Any]
    model_name: str
    media_type: str = "none"
    media_summary: Optional[str] = None
    generation_settings: dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[str] = None


class PaginatedHistoryResponse(BaseModel):
    items: list[GenerationHistoryItem]
    total: int
    page: int
    page_size: int


class SaveFavoriteRequest(BaseModel):
    generation_id: Optional[str] = None
    platform: PlatformEnum
    caption_text: str = Field(..., min_length=1, max_length=5000)
    hashtags: list[str] = Field(default_factory=list)


class FavoriteCaptionItem(BaseModel):
    id: str
    user_id: str
    generation_id: Optional[str] = None
    platform: str
    caption_text: str
    hashtags: list[str] = Field(default_factory=list)
    created_at: Optional[str] = None


class PaginatedFavoritesResponse(BaseModel):
    items: list[FavoriteCaptionItem]
    total: int
    page: int
    page_size: int
