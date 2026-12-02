import logging
from typing import Any, Optional

from supabase import Client, create_client

from app.core.config import Settings, get_settings
from app.schemas.caption import SaveGenerationRequest, SaveGenerationResponse
from app.schemas.generation import (
    FavoriteCaptionItem,
    GenerationHistoryItem,
    PaginatedFavoritesResponse,
    PaginatedHistoryResponse,
    SaveFavoriteRequest,
)
from app.schemas.preferences import (
    UpdateUserPreferencesRequest,
    UserPreferencesSchema,
)

logger = logging.getLogger(__name__)


class SupabaseServiceError(Exception):
    """Raised when Supabase is misconfigured or a database operation fails."""

    def __init__(self, message: str, status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class SupabaseService:
    """Service for user-scoped and backend-validated Supabase PostgreSQL operations."""

    GENERATIONS_TABLE = "caption_generations"
    FAVORITES_TABLE = "saved_captions"
    PREFERENCES_TABLE = "user_preferences"

    def __init__(
        self,
        settings: Optional[Settings] = None,
        client: Optional[Client] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._client = client

    def _get_client(self, access_token: Optional[str] = None) -> Client:
        if self._client is not None:
            return self._client

        if not self.settings.SUPABASE_URL:
            raise SupabaseServiceError(
                "Supabase URL is not configured on the server.",
                status_code=503,
            )

        # Prefer user-scoped request with publishable key + JWT so RLS is enforced
        if access_token and self.settings.SUPABASE_PUBLISHABLE_KEY:
            try:
                client = create_client(
                    self.settings.SUPABASE_URL,
                    self.settings.SUPABASE_PUBLISHABLE_KEY,
                )
                client.postgrest.auth(access_token)
                return client
            except Exception as exc:
                logger.error("Failed to create user-scoped Supabase client: %s", type(exc).__name__)
                raise SupabaseServiceError(
                    "Unable to connect to the database service.",
                    status_code=503,
                ) from exc

        if not self.settings.SUPABASE_SECRET_KEY:
            raise SupabaseServiceError(
                "Supabase credentials are not configured on the server.",
                status_code=503,
            )

        try:
            self._client = create_client(
                self.settings.SUPABASE_URL,
                self.settings.SUPABASE_SECRET_KEY,
            )
            return self._client
        except Exception as exc:
            logger.error("Failed to initialize Supabase client: %s", type(exc).__name__)
            raise SupabaseServiceError(
                "Unable to connect to the database service.",
                status_code=503,
            ) from exc

    # ------------------------------------------------------------------
    # Generations
    # ------------------------------------------------------------------
    def save_generation(
        self,
        payload: SaveGenerationRequest,
        user_id: str,
        access_token: Optional[str] = None,
    ) -> SaveGenerationResponse:
        client = self._get_client(access_token=access_token)

        serialized_results: dict[str, Any] = {
            platform_key: result.model_dump(mode="json")
            for platform_key, result in payload.generated_results.items()
        }

        record = {
            "user_id": user_id,
            "input_mode": payload.input_mode.value,
            "description": payload.description.strip() if payload.description else None,
            "platforms": [p.value for p in payload.platforms],
            "generated_results": serialized_results,
            "model_name": payload.model_name,
            "media_type": payload.media_type,
            "media_summary": payload.media_summary,
            "generation_settings": payload.generation_settings.model_dump(mode="json"),
        }

        try:
            response = client.table(self.GENERATIONS_TABLE).insert(record).execute()
        except Exception as exc:
            logger.error("Supabase insert failed: %s", type(exc).__name__)
            raise SupabaseServiceError(
                "Failed to save caption generation to the database.",
                status_code=502,
            ) from exc

        data = getattr(response, "data", None)
        if not data or not isinstance(data, list):
            raise SupabaseServiceError(
                "Database did not return the saved record.",
                status_code=502,
            )

        inserted = data[0]
        return SaveGenerationResponse(
            status="saved",
            id=str(inserted.get("id", "")),
            created_at=inserted.get("created_at"),
            message="Generation saved successfully.",
        )

    # ------------------------------------------------------------------
    # History
    # ------------------------------------------------------------------
    def list_history(
        self,
        user_id: str,
        access_token: Optional[str] = None,
        platform: Optional[str] = None,
        input_mode: Optional[str] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 12,
    ) -> PaginatedHistoryResponse:
        client = self._get_client(access_token=access_token)
        offset = (page - 1) * page_size

        try:
            query = (
                client.table(self.GENERATIONS_TABLE)
                .select("*", count="exact")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
            )
            if platform:
                query = query.contains("platforms", [platform])
            if input_mode:
                if input_mode == "image":
                    query = query.in_("input_mode", ["image", "image_description"])
                elif input_mode == "video":
                    query = query.in_("input_mode", ["video", "video_description"])
                else:
                    query = query.eq("input_mode", input_mode)
            if search and search.strip():
                query = query.ilike("description", f"%{search.strip()}%")

            response = query.range(offset, offset + page_size - 1).execute()
        except Exception as exc:
            logger.error("Failed to query generation history: %s", type(exc).__name__)
            raise SupabaseServiceError("Failed to retrieve generation history.", status_code=502) from exc

        rows = getattr(response, "data", None) or []
        total = getattr(response, "count", None)
        if total is None:
            total = len(rows)

        items = [GenerationHistoryItem(**row) for row in rows]
        return PaginatedHistoryResponse(items=items, total=total, page=page, page_size=page_size)

    def get_history_item(
        self,
        generation_id: str,
        user_id: str,
        access_token: Optional[str] = None,
    ) -> GenerationHistoryItem:
        client = self._get_client(access_token=access_token)
        try:
            response = (
                client.table(self.GENERATIONS_TABLE)
                .select("*")
                .eq("id", generation_id)
                .eq("user_id", user_id)
                .limit(1)
                .execute()
            )
        except Exception as exc:
            logger.error("Failed to fetch generation item: %s", type(exc).__name__)
            raise SupabaseServiceError("Failed to retrieve generation.", status_code=502) from exc

        rows = getattr(response, "data", None) or []
        if not rows:
            raise SupabaseServiceError("Generation not found.", status_code=404)
        return GenerationHistoryItem(**rows[0])

    def delete_history_item(
        self,
        generation_id: str,
        user_id: str,
        access_token: Optional[str] = None,
    ) -> None:
        client = self._get_client(access_token=access_token)
        try:
            response = (
                client.table(self.GENERATIONS_TABLE)
                .delete()
                .eq("id", generation_id)
                .eq("user_id", user_id)
                .execute()
            )
        except Exception as exc:
            logger.error("Failed to delete generation: %s", type(exc).__name__)
            raise SupabaseServiceError("Failed to delete generation.", status_code=502) from exc

        rows = getattr(response, "data", None) or []
        if not rows:
            raise SupabaseServiceError("Generation not found or not owned by user.", status_code=404)

    # ------------------------------------------------------------------
    # Favorites / Saved Captions
    # ------------------------------------------------------------------
    def save_favorite(
        self,
        payload: SaveFavoriteRequest,
        user_id: str,
        access_token: Optional[str] = None,
    ) -> FavoriteCaptionItem:
        client = self._get_client(access_token=access_token)
        caption_clean = payload.caption_text.strip()

        try:
            # Check for existing duplicate first
            existing = (
                client.table(self.FAVORITES_TABLE)
                .select("*")
                .eq("user_id", user_id)
                .eq("platform", payload.platform.value)
                .eq("caption_text", caption_clean)
                .limit(1)
                .execute()
            )
            existing_rows = getattr(existing, "data", None) or []
            if existing_rows:
                return FavoriteCaptionItem(**existing_rows[0])

            record = {
                "user_id": user_id,
                "generation_id": payload.generation_id,
                "platform": payload.platform.value,
                "caption_text": caption_clean,
                "hashtags": payload.hashtags,
            }
            response = client.table(self.FAVORITES_TABLE).insert(record).execute()
        except Exception as exc:
            logger.error("Failed to save favorite caption: %s", type(exc).__name__)
            raise SupabaseServiceError("Failed to save caption to favorites.", status_code=502) from exc

        rows = getattr(response, "data", None) or []
        if not rows:
            raise SupabaseServiceError("Database did not return saved caption.", status_code=502)
        return FavoriteCaptionItem(**rows[0])

    def list_favorites(
        self,
        user_id: str,
        access_token: Optional[str] = None,
        platform: Optional[str] = None,
        page: int = 1,
        page_size: int = 15,
    ) -> PaginatedFavoritesResponse:
        client = self._get_client(access_token=access_token)
        offset = (page - 1) * page_size
        try:
            query = (
                client.table(self.FAVORITES_TABLE)
                .select("*", count="exact")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
            )
            if platform:
                query = query.eq("platform", platform)

            response = query.range(offset, offset + page_size - 1).execute()
        except Exception as exc:
            logger.error("Failed to list favorites: %s", type(exc).__name__)
            raise SupabaseServiceError("Failed to retrieve saved captions.", status_code=502) from exc

        rows = getattr(response, "data", None) or []
        total = getattr(response, "count", None)
        if total is None:
            total = len(rows)

        return PaginatedFavoritesResponse(
            items=[FavoriteCaptionItem(**row) for row in rows],
            total=total,
            page=page,
            page_size=page_size,
        )

    def delete_favorite(
        self,
        caption_id: str,
        user_id: str,
        access_token: Optional[str] = None,
    ) -> None:
        client = self._get_client(access_token=access_token)
        try:
            response = (
                client.table(self.FAVORITES_TABLE)
                .delete()
                .eq("id", caption_id)
                .eq("user_id", user_id)
                .execute()
            )
        except Exception as exc:
            logger.error("Failed to delete favorite: %s", type(exc).__name__)
            raise SupabaseServiceError("Failed to remove saved caption.", status_code=502) from exc

        rows = getattr(response, "data", None) or []
        if not rows:
            raise SupabaseServiceError("Saved caption not found.", status_code=404)

    # ------------------------------------------------------------------
    # User Preferences
    # ------------------------------------------------------------------
    def get_preferences(
        self,
        user_id: str,
        access_token: Optional[str] = None,
    ) -> UserPreferencesSchema:
        client = self._get_client(access_token=access_token)
        try:
            response = (
                client.table(self.PREFERENCES_TABLE)
                .select("*")
                .eq("user_id", user_id)
                .limit(1)
                .execute()
            )
        except Exception as exc:
            logger.error("Failed to fetch user preferences: %s", type(exc).__name__)
            raise SupabaseServiceError("Failed to retrieve user preferences.", status_code=502) from exc

        rows = getattr(response, "data", None) or []
        if not rows:
            return UserPreferencesSchema()
        return UserPreferencesSchema(**rows[0])

    def upsert_preferences(
        self,
        payload: UpdateUserPreferencesRequest,
        user_id: str,
        access_token: Optional[str] = None,
    ) -> UserPreferencesSchema:
        client = self._get_client(access_token=access_token)
        record = {
            "user_id": user_id,
            "default_tone": payload.default_tone,
            "default_language": payload.default_language,
            "default_audience": payload.default_audience,
            "emoji_preference": payload.emoji_preference,
            "caption_length": payload.caption_length,
            "updated_at": "now()",
        }
        try:
            response = (
                client.table(self.PREFERENCES_TABLE)
                .upsert(record, on_conflict="user_id")
                .execute()
            )
        except Exception as exc:
            logger.error("Failed to update preferences: %s", type(exc).__name__)
            raise SupabaseServiceError("Failed to update user preferences.", status_code=502) from exc

        rows = getattr(response, "data", None) or []
        if not rows:
            return UserPreferencesSchema(**payload.model_dump())
        return UserPreferencesSchema(**rows[0])

    def check_configured(self) -> bool:
        return bool(self.settings.SUPABASE_URL and self.settings.SUPABASE_SECRET_KEY)
