import pytest

from app.services.ai_usage_service import AIUsageService
from app.services.usage_service import UsageService, _daily_fallback_counts, _minute_buckets


@pytest.fixture(autouse=True)
def isolate_usage_and_ai_logging(monkeypatch):
    """Prevent automated tests from hitting live Supabase usage/logging tables or rate limits."""
    _minute_buckets.clear()
    _daily_fallback_counts.clear()
    monkeypatch.setattr(UsageService, "_get_today_count", lambda self, user_id, ip_hash: 0)
    monkeypatch.setattr(UsageService, "record_generation", lambda self, *args, **kwargs: None)
    monkeypatch.setattr(AIUsageService, "log_attempts", lambda self, *args, **kwargs: None)
