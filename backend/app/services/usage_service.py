import hashlib
import logging
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings
from app.services.supabase_service import SupabaseService

logger = logging.getLogger(__name__)

# In-memory per-minute sliding window rate limiters (key -> deque of timestamps)
_minute_buckets: dict[str, deque[float]] = defaultdict(deque)
# In-memory fallback daily counters when DB usage table is unavailable
_daily_fallback_counts: dict[tuple[str, str], int] = defaultdict(int)


def hash_ip(ip_address: Optional[str]) -> str:
    raw = (ip_address or "unknown").encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24]


class UsageService:
    """Tracks generation usage, enforces per-minute rate limits and daily quotas."""

    USAGE_TABLE = "generation_usage"

    def __init__(
        self,
        settings: Optional[Settings] = None,
        supabase_service: Optional[SupabaseService] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.supabase_service = supabase_service or SupabaseService(settings=self.settings)

    def check_rate_limit_and_quota(
        self,
        user_id: Optional[str],
        client_ip: Optional[str],
    ) -> None:
        now = time.monotonic()
        bucket_key = f"user:{user_id}" if user_id else f"ip:{hash_ip(client_ip)}"
        window = _minute_buckets[bucket_key]

        while window and now - window[0] > 60.0:
            window.popleft()

        if len(window) >= self.settings.RATE_LIMIT_PER_MINUTE:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait a minute before generating again.",
            )
        window.append(now)

        # Daily quota check
        daily_limit = (
            self.settings.DAILY_USER_GENERATION_LIMIT
            if user_id
            else self.settings.DAILY_GUEST_IP_LIMIT
        )
        used_today = self._get_today_count(user_id=user_id, ip_hash=hash_ip(client_ip))
        if used_today >= daily_limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Daily generation limit ({daily_limit}) reached. "
                    "Please try again tomorrow."
                ),
            )

    def _get_today_count(self, user_id: Optional[str], ip_hash: str) -> int:
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        start_of_day = f"{today_str}T00:00:00+00:00"
        fallback_key = (today_str, f"user:{user_id}" if user_id else f"ip:{ip_hash}")

        if not self.supabase_service.check_configured():
            return _daily_fallback_counts[fallback_key]

        try:
            client = self.supabase_service._get_client()
            query = (
                client.table(self.USAGE_TABLE)
                .select("id", count="exact")
                .gte("created_at", start_of_day)
            )
            if user_id:
                query = query.eq("user_id", user_id)
            else:
                query = query.eq("client_ip_hash", ip_hash)
            res = query.execute()
            count = getattr(res, "count", None)
            if count is not None:
                return int(count)
        except Exception:
            pass
        return _daily_fallback_counts[fallback_key]

    def record_generation(
        self,
        user_id: Optional[str],
        client_ip: Optional[str],
        model_name: str,
        input_mode: str,
        platforms: list[str],
        gen_status: str,
        duration_ms: int,
        error_category: Optional[str] = None,
    ) -> None:
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        ip_h = hash_ip(client_ip)
        fallback_key = (today_str, f"user:{user_id}" if user_id else f"ip:{ip_h}")
        _daily_fallback_counts[fallback_key] += 1

        if not self.supabase_service.check_configured():
            return

        try:
            client = self.supabase_service._get_client()
            client.table(self.USAGE_TABLE).insert(
                {
                    "user_id": user_id,
                    "client_ip_hash": None if user_id else ip_h,
                    "provider": self.settings.LLM_PROVIDER,
                    "model_name": model_name,
                    "input_mode": input_mode,
                    "platforms": platforms,
                    "status": gen_status,
                    "duration_ms": duration_ms,
                    "error_category": error_category,
                }
            ).execute()
        except Exception as exc:
            logger.debug("Usage record skipped: %s", type(exc).__name__)

    def get_user_usage_summary(self, user_id: str) -> dict[str, int]:
        used_today = self._get_today_count(user_id=user_id, ip_hash="")
        limit = self.settings.DAILY_USER_GENERATION_LIMIT
        return {
            "used_today": used_today,
            "daily_limit": limit,
            "remaining_today": max(0, limit - used_today),
        }
