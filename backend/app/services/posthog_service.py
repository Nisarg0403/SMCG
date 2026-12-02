import logging
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class PostHogService:
    """Backend-only service for querying PostHog website and product analytics."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()

    def is_configured(self) -> bool:
        return bool(self.settings.POSTHOG_PERSONAL_API_KEY and self.settings.POSTHOG_PROJECT_ID)

    def _run_hogql_query(self, hogql: str) -> list[list[Any]]:
        url = (
            f"{self.settings.POSTHOG_HOST.rstrip('/')}/api/projects/"
            f"{self.settings.POSTHOG_PROJECT_ID}/query/"
        )
        resp = httpx.post(
            url,
            headers={
                "Authorization": f"Bearer {self.settings.POSTHOG_PERSONAL_API_KEY}",
                "Content-Type": "application/json",
            },
            json={"query": {"kind": "HogQLQuery", "query": hogql}},
            timeout=15,
        )
        if resp.status_code >= 400:
            raise RuntimeError(f"PostHog query failed with HTTP {resp.status_code}")
        return resp.json().get("results") or []

    def get_analytics_summary(
        self,
        start_dt: datetime,
        end_dt: datetime,
    ) -> dict[str, Any]:
        if not self.is_configured():
            return {
                "configured": False,
                "message": "PostHog backend credentials (POSTHOG_PERSONAL_API_KEY, POSTHOG_PROJECT_ID) are not configured.",
                "total_visitors": None,
                "unique_visitors": None,
                "total_page_views": None,
                "sessions": None,
                "traffic_sources": [],
                "device_categories": [],
                "event_counts": {},
            }

        start_iso = start_dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        end_iso = end_dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        try:
            overview_rows = self._run_hogql_query(
                f"""
                SELECT
                    count(DISTINCT distinct_id) AS unique_visitors,
                    countIf(event = '$pageview') AS page_views,
                    count(DISTINCT properties.$session_id) AS sessions
                FROM events
                WHERE timestamp >= toDateTime('{start_iso}')
                  AND timestamp <= toDateTime('{end_iso}')
                """
            )
            unique_visitors = int(overview_rows[0][0]) if overview_rows else 0
            page_views = int(overview_rows[0][1]) if overview_rows else 0
            sessions = int(overview_rows[0][2]) if overview_rows else 0

            source_rows = self._run_hogql_query(
                f"""
                SELECT
                    coalesce(nullIf(properties.$referring_domain, ''), 'Direct') AS source,
                    count(DISTINCT distinct_id) AS visitors
                FROM events
                WHERE event = '$pageview'
                  AND timestamp >= toDateTime('{start_iso}')
                  AND timestamp <= toDateTime('{end_iso}')
                GROUP BY source
                ORDER BY visitors DESC
                LIMIT 8
                """
            )
            traffic_sources = [
                {"source": str(r[0]), "visitors": int(r[1])} for r in source_rows
            ]

            device_rows = self._run_hogql_query(
                f"""
                SELECT
                    coalesce(nullIf(properties.$device_type, ''), 'Unknown') AS device,
                    count(DISTINCT distinct_id) AS visitors
                FROM events
                WHERE event = '$pageview'
                  AND timestamp >= toDateTime('{start_iso}')
                  AND timestamp <= toDateTime('{end_iso}')
                GROUP BY device
                ORDER BY visitors DESC
                LIMIT 6
                """
            )
            device_categories = [
                {"device": str(r[0]), "visitors": int(r[1])} for r in device_rows
            ]

            event_rows = self._run_hogql_query(
                f"""
                SELECT event, count() AS cnt
                FROM events
                WHERE event IN (
                    'user_signed_up', 'user_logged_in',
                    'generation_started', 'generation_succeeded', 'generation_failed',
                    'caption_copied', 'caption_saved'
                )
                  AND timestamp >= toDateTime('{start_iso}')
                  AND timestamp <= toDateTime('{end_iso}')
                GROUP BY event
                """
            )
            event_counts = {str(r[0]): int(r[1]) for r in event_rows}

            return {
                "configured": True,
                "message": "Live PostHog analytics loaded.",
                "total_visitors": sessions,
                "unique_visitors": unique_visitors,
                "total_page_views": page_views,
                "sessions": sessions,
                "traffic_sources": traffic_sources,
                "device_categories": device_categories,
                "event_counts": event_counts,
            }
        except Exception as exc:
            logger.warning("PostHog analytics query failed: %s", type(exc).__name__)
            return {
                "configured": True,
                "message": "Unable to fetch PostHog analytics at the moment.",
                "total_visitors": None,
                "unique_visitors": None,
                "total_page_views": None,
                "sessions": None,
                "traffic_sources": [],
                "device_categories": [],
                "event_counts": {},
            }
