from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    ENVIRONMENT: str = "development"  # development | staging | production

    LLM_PROVIDER: str = "openrouter"
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL: str = "nvidia/nemotron-3.5-super-vl:free"
    BACKUP_MODEL: str = "google/gemma-4-26b-a4b-it:free"
    ALLOW_PAID_FALLBACK: bool = False

    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""
    SUPABASE_SECRET_KEY: str = ""

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    ALLOWED_ORIGINS: str = ""

    MAX_IMAGE_SIZE_MB: int = 10
    MAX_VIDEO_SIZE_MB: int = 25
    MAX_VIDEO_DURATION_SECONDS: int = 60
    VIDEO_MAX_SIZE_MB: int | None = None
    VIDEO_MAX_DURATION_SECONDS: int | None = None
    VIDEO_FALLBACK_MAX_FRAMES: int = 6

    LLM_TIMEOUT_SECONDS: int = 45
    LLM_MAX_RETRIES: int = 2

    # Usage limits & rate limiting (configurable, no hardcoded provider assumptions)
    DAILY_USER_GENERATION_LIMIT: int = 50
    DAILY_GUEST_IP_LIMIT: int = 15
    RATE_LIMIT_PER_MINUTE: int = 20

    # Custom Email System & Supabase Send Email Hook
    SEND_EMAIL_HOOK_SECRET: str = ""
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    RESEND_API_KEY: str = ""
    RESEND_FROM_EMAIL: str = ""

    # Admin & Analytics (Backend Only)
    ADMIN_EMAILS: str = "nisargvakharia92@gmail.com"
    USD_TO_INR_RATE: float = 84.0
    POSTHOG_PERSONAL_API_KEY: str = ""
    POSTHOG_PROJECT_ID: str = ""
    POSTHOG_HOST: str = "https://us.posthog.com"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        raw = self.ALLOWED_ORIGINS.strip() or self.CORS_ORIGINS
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    @property
    def max_image_size_bytes(self) -> int:
        return self.MAX_IMAGE_SIZE_MB * 1024 * 1024

    @property
    def effective_video_max_mb(self) -> int:
        return self.VIDEO_MAX_SIZE_MB if self.VIDEO_MAX_SIZE_MB is not None else self.MAX_VIDEO_SIZE_MB

    @property
    def effective_video_max_duration(self) -> int:
        return (
            self.VIDEO_MAX_DURATION_SECONDS
            if self.VIDEO_MAX_DURATION_SECONDS is not None
            else self.MAX_VIDEO_DURATION_SECONDS
        )

    @property
    def max_video_size_bytes(self) -> int:
        return self.effective_video_max_mb * 1024 * 1024

    @property
    def admin_emails_list(self) -> set[str]:
        return {
            email.strip().lower()
            for email in self.ADMIN_EMAILS.split(",")
            if email.strip()
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
