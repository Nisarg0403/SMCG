import logging
import time
from typing import Any, Optional

from app.core.config import Settings, get_settings
from app.services.supabase_service import SupabaseService

logger = logging.getLogger(__name__)


class AIUsageService:
    """Persists individual AI API call telemetry and cost records to ai_usage_logs."""

    TABLE_NAME = "ai_usage_logs"

    def __init__(
        self,
        settings: Optional[Settings] = None,
        supabase_service: Optional[SupabaseService] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.supabase_service = supabase_service or SupabaseService(settings=self.settings)

    def log_attempts(
        self,
        request_id: str,
        user_id: Optional[str],
        input_type: str,
        attempts: list[dict[str, Any]],
    ) -> None:
        """Persist AI call attempts with idempotency key (request_id, attempt_index) and retries."""
        if not attempts or not self.supabase_service.check_configured():
            return

        rows: list[dict[str, Any]] = []
        for idx, att in enumerate(attempts, start=1):
            cost_val = att.get("cost_usd")
            rows.append(
                {
                    "request_id": request_id,
                    "attempt_index": idx,
                    "user_id": user_id,
                    "generation_id": att.get("generation_id"),
                    "model_name": att.get("model_name") or self.settings.OPENROUTER_MODEL,
                    "provider": att.get("provider") or self.settings.LLM_PROVIDER,
                    "input_type": input_type,
                    "platforms": [att["platform"]] if att.get("platform") else [],
                    "prompt_tokens": att.get("prompt_tokens"),
                    "completion_tokens": att.get("completion_tokens"),
                    "total_tokens": att.get("total_tokens"),
                    "cost_usd": round(float(cost_val), 8) if cost_val is not None else None,
                    "cost_is_actual": bool(att.get("cost_is_actual", False)),
                    "latency_ms": int(att.get("latency_ms") or 0),
                    "status": "success" if att.get("status") == "success" else "failed",
                    "fallback_used": bool(att.get("fallback_used", False)),
                    "error_category": att.get("error_category"),
                }
            )

        for retry in range(3):
            try:
                client = self.supabase_service._get_client()
                client.table(self.TABLE_NAME).upsert(
                    rows, on_conflict="request_id,attempt_index"
                ).execute()
                return
            except Exception as exc:
                logger.warning(
                    "Failed to log AI usage (attempt %d/3): %s",
                    retry + 1,
                    type(exc).__name__,
                )
                if retry < 2:
                    time.sleep(0.2)
