import logging
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Optional

import httpx

from app.core.config import Settings, get_settings
from app.services.posthog_service import PostHogService
from app.services.supabase_service import SupabaseService
from app.services.video_service import FFmpegUnavailableError, get_ffmpeg_binary

logger = logging.getLogger(__name__)

_fx_cache: dict[str, Any] = {"rate": None, "fetched_at": 0.0}
FX_CACHE_TTL_SECONDS = 6 * 3600


def resolve_date_range(
    range_key: str = "7d",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> tuple[datetime, datetime]:
    now = datetime.now(timezone.utc)
    if range_key == "custom" and start_date and end_date:
        try:
            s_dt = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            if s_dt.tzinfo is None:
                s_dt = s_dt.replace(tzinfo=timezone.utc)
            e_dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
            if e_dt.tzinfo is None:
                e_dt = e_dt.replace(tzinfo=timezone.utc)
            if e_dt.hour == 0 and e_dt.minute == 0 and len(end_date) <= 10:
                e_dt = e_dt.replace(hour=23, minute=59, second=59)
            return s_dt, e_dt
        except ValueError:
            pass

    if range_key == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return start, now
    if range_key == "30d":
        return now - timedelta(days=30), now
    if range_key == "90d":
        return now - timedelta(days=90), now
    return now - timedelta(days=7), now


class AdminService:
    """Aggregates operational, AI cost, model performance, user, and health metrics."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        supabase_service: Optional[SupabaseService] = None,
        posthog_service: Optional[PostHogService] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.supabase_service = supabase_service or SupabaseService(settings=self.settings)
        self.posthog_service = posthog_service or PostHogService(settings=self.settings)

    def _get_usd_to_inr_rate(self) -> tuple[float, str]:
        """Fetch live USD->INR exchange rate (cached 6h) with configured fallback."""
        now = time.monotonic()
        if _fx_cache["rate"] is not None and (now - _fx_cache["fetched_at"]) < FX_CACHE_TTL_SECONDS:
            return float(_fx_cache["rate"]), "live"
        try:
            resp = httpx.get("https://open.er-api.com/v6/latest/USD", timeout=4.0)
            if resp.status_code == 200:
                inr = (resp.json().get("rates") or {}).get("INR")
                if inr is not None:
                    rate = round(float(inr), 4)
                    _fx_cache["rate"] = rate
                    _fx_cache["fetched_at"] = now
                    return rate, "live"
        except Exception as exc:
            logger.debug("Live FX lookup failed, using fallback: %s", type(exc).__name__)
        return self.settings.USD_TO_INR_RATE, "configured_fallback"

    def _fetch_usage_logs(self, start_dt: datetime, end_dt: datetime) -> list[dict[str, Any]]:
        if not self.supabase_service.check_configured():
            return []
        ai_rows: list[dict[str, Any]] = []
        try:
            client = self.supabase_service._get_client()
            res = (
                client.table("ai_usage_logs")
                .select("*")
                .gte("created_at", start_dt.isoformat())
                .lte("created_at", end_dt.isoformat())
                .order("created_at", desc=True)
                .limit(5000)
                .execute()
            )
            ai_rows = getattr(res, "data", None) or []
        except Exception as exc:
            logger.warning("Failed to query ai_usage_logs: %s", type(exc).__name__)

        # Include historical generation_usage rows predating ai_usage_logs without double-counting
        try:
            client = self.supabase_service._get_client()
            cutoff = ai_rows[-1]["created_at"] if ai_rows else end_dt.isoformat()
            q = (
                client.table("generation_usage")
                .select("*")
                .gte("created_at", start_dt.isoformat())
                .order("created_at", desc=True)
                .limit(5000)
            )
            if ai_rows:
                q = q.lt("created_at", cutoff)
            else:
                q = q.lte("created_at", cutoff)
            gen_res = q.execute()
            for r in getattr(gen_res, "data", None) or []:
                ai_rows.append(
                    {
                        "id": r.get("id"),
                        "user_id": r.get("user_id"),
                        "model_name": r.get("model_name"),
                        "provider": r.get("provider") or "openrouter",
                        "input_type": r.get("input_mode") or "text",
                        "platforms": r.get("platforms") or [],
                        "prompt_tokens": None,
                        "completion_tokens": None,
                        "total_tokens": None,
                        "cost_usd": None,
                        "cost_is_actual": False,
                        "latency_ms": r.get("duration_ms") or 0,
                        "status": "success" if r.get("status") in ("success", "partial_success") else "failed",
                        "fallback_used": False,
                        "error_category": r.get("error_category"),
                        "created_at": r.get("created_at"),
                    }
                )
        except Exception as exc:
            logger.debug("Historical generation_usage fallback skipped: %s", type(exc).__name__)

        return ai_rows

    def _fetch_all_auth_users(self) -> list[Any]:
        if not self.supabase_service.check_configured():
            return []
        try:
            client = self.supabase_service._get_client()
            users = client.auth.admin.list_users(page=1, per_page=1000)
            if isinstance(users, list):
                return users
            return getattr(users, "users", None) or []
        except Exception as exc:
            logger.warning("Failed to list Supabase Auth users: %s", type(exc).__name__)
            return []

    def get_overview(
        self,
        range_key: str = "7d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict[str, Any]:
        start_dt, end_dt = resolve_date_range(range_key, start_date, end_date)
        logs = self._fetch_usage_logs(start_dt, end_dt)
        users = self._fetch_all_auth_users()
        analytics = self.posthog_service.get_analytics_summary(start_dt, end_dt)

        new_registrations = 0
        for u in users:
            created_raw = getattr(u, "created_at", None)
            if isinstance(created_raw, str):
                try:
                    c_dt = datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
                    if start_dt <= c_dt <= end_dt:
                        new_registrations += 1
                except ValueError:
                    pass
            elif isinstance(created_raw, datetime):
                c_dt = created_raw if created_raw.tzinfo else created_raw.replace(tzinfo=timezone.utc)
                if start_dt <= c_dt <= end_dt:
                    new_registrations += 1

        total_gens = len(logs)
        success_gens = sum(1 for r in logs if r.get("status") == "success")
        failed_gens = sum(1 for r in logs if r.get("status") == "failed")

        actual_costs = [
            Decimal(str(r["cost_usd"]))
            for r in logs
            if r.get("cost_usd") is not None and r.get("cost_is_actual")
        ]
        total_cost_usd = float(sum(actual_costs, Decimal("0"))) if actual_costs else None
        avg_cost_usd = (
            float(sum(actual_costs, Decimal("0")) / Decimal(success_gens))
            if actual_costs and success_gens > 0
            else None
        )

        usd_to_inr_rate, rate_source = self._get_usd_to_inr_rate()

        return {
            "range": range_key,
            "start_date": start_dt.isoformat(),
            "end_date": end_dt.isoformat(),
            "website": {
                "configured": analytics["configured"],
                "total_visitors": analytics["total_visitors"],
                "unique_visitors": analytics["unique_visitors"],
                "total_page_views": analytics["total_page_views"],
            },
            "users": {
                "registered_users": len(users),
                "new_registrations": new_registrations,
            },
            "generations": {
                "total_generations": total_gens,
                "successful_generations": success_gens,
                "failed_generations": failed_gens,
            },
            "costs": {
                "total_ai_expenditure_usd": round(total_cost_usd, 6) if total_cost_usd is not None else None,
                "total_ai_expenditure_inr": (
                    round(total_cost_usd * usd_to_inr_rate, 2)
                    if total_cost_usd is not None
                    else None
                ),
                "avg_cost_per_success_usd": round(avg_cost_usd, 6) if avg_cost_usd is not None else None,
                "cost_available": total_cost_usd is not None,
                "usd_to_inr_rate": usd_to_inr_rate,
                "rate_source": rate_source,
            },
            "active_model": self.settings.OPENROUTER_MODEL,
            "backup_model": self.settings.BACKUP_MODEL,
        }

    def get_analytics(
        self,
        range_key: str = "7d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict[str, Any]:
        start_dt, end_dt = resolve_date_range(range_key, start_date, end_date)
        data = self.posthog_service.get_analytics_summary(start_dt, end_dt)
        data["start_date"] = start_dt.isoformat()
        data["end_date"] = end_dt.isoformat()
        return data

    def get_users(
        self,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
    ) -> dict[str, Any]:
        users = self._fetch_all_auth_users()

        # Count generations per user from caption_generations (metadata only, no caption text)
        gen_counts: dict[str, int] = defaultdict(int)
        if self.supabase_service.check_configured():
            try:
                client = self.supabase_service._get_client()
                res = client.table("caption_generations").select("user_id").execute()
                for row in getattr(res, "data", None) or []:
                    uid = row.get("user_id")
                    if uid:
                        gen_counts[str(uid)] += 1
            except Exception:
                pass

        formatted = []
        search_q = (search or "").strip().lower()
        for u in users:
            email = getattr(u, "email", None) or ""
            uid = str(getattr(u, "id", ""))
            if search_q and search_q not in email.lower():
                continue
            confirmed_at = getattr(u, "email_confirmed_at", None)
            formatted.append(
                {
                    "id": uid,
                    "email": email,
                    "created_at": str(getattr(u, "created_at", "") or ""),
                    "last_sign_in_at": str(getattr(u, "last_sign_in_at", "") or "") or None,
                    "status": "verified" if confirmed_at else "pending_verification",
                    "generation_count": gen_counts.get(uid, 0),
                }
            )

        total = len(formatted)
        start_idx = (page - 1) * page_size
        return {
            "items": formatted[start_idx : start_idx + page_size],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    def get_ai_usage(
        self,
        range_key: str = "7d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict[str, Any]:
        start_dt, end_dt = resolve_date_range(range_key, start_date, end_date)
        logs = self._fetch_usage_logs(start_dt, end_dt)

        total_requests = len(logs)
        failed_requests = sum(1 for r in logs if r.get("status") == "failed")
        actual_rows = [
            r for r in logs if r.get("cost_usd") is not None and r.get("cost_is_actual")
        ]

        total_cost = sum((Decimal(str(r["cost_usd"])) for r in actual_rows), Decimal("0"))
        has_actual_cost = len(actual_rows) > 0

        by_model: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
        by_modality: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
        by_platform: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
        daily_cost: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))

        for r in actual_rows:
            c = Decimal(str(r["cost_usd"]))
            by_model[r.get("model_name") or "unknown"] += c
            by_modality[r.get("input_type") or "unknown"] += c
            for p in r.get("platforms") or []:
                by_platform[p] += c
            day = str(r.get("created_at") or "")[:10]
            if day:
                daily_cost[day] += c

        avg_cost = (
            float(total_cost / Decimal(total_requests))
            if has_actual_cost and total_requests > 0
            else None
        )

        usd_to_inr_rate, rate_source = self._get_usd_to_inr_rate()

        return {
            "range": range_key,
            "total_requests": total_requests,
            "failed_requests": failed_requests,
            "cost_available": has_actual_cost,
            "total_cost_usd": round(float(total_cost), 6) if has_actual_cost else None,
            "total_cost_inr": (
                round(float(total_cost) * usd_to_inr_rate, 2)
                if has_actual_cost
                else None
            ),
            "avg_cost_per_request_usd": round(avg_cost, 6) if avg_cost is not None else None,
            "usd_to_inr_rate": usd_to_inr_rate,
            "rate_source": rate_source,
            "cost_by_model": [
                {"model": k, "cost_usd": round(float(v), 6)} for k, v in by_model.items()
            ],
            "cost_by_modality": [
                {"modality": k, "cost_usd": round(float(v), 6)} for k, v in by_modality.items()
            ],
            "cost_by_platform": [
                {"platform": k, "cost_usd": round(float(v), 6)} for k, v in by_platform.items()
            ],
            "daily_expenditure": [
                {"date": k, "cost_usd": round(float(v), 6)}
                for k, v in sorted(daily_cost.items())
            ],
        }

    def get_model_performance(
        self,
        range_key: str = "7d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict[str, Any]:
        start_dt, end_dt = resolve_date_range(range_key, start_date, end_date)
        logs = self._fetch_usage_logs(start_dt, end_dt)

        stats: dict[str, dict[str, Any]] = {}
        for r in logs:
            m = r.get("model_name") or "unknown"
            if m not in stats:
                stats[m] = {
                    "model_name": m,
                    "requests": 0,
                    "successes": 0,
                    "failures": 0,
                    "fallbacks": 0,
                    "total_latency_ms": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "actual_cost_usd": Decimal("0"),
                    "has_cost": False,
                }
            s = stats[m]
            s["requests"] += 1
            if r.get("status") == "success":
                s["successes"] += 1
            else:
                s["failures"] += 1
            if r.get("fallback_used"):
                s["fallbacks"] += 1
            s["total_latency_ms"] += int(r.get("latency_ms") or 0)
            s["prompt_tokens"] += int(r.get("prompt_tokens") or 0)
            s["completion_tokens"] += int(r.get("completion_tokens") or 0)
            if r.get("cost_usd") is not None and r.get("cost_is_actual"):
                s["actual_cost_usd"] += Decimal(str(r["cost_usd"]))
                s["has_cost"] = True

        models_list = []
        for s in stats.values():
            reqs = max(1, s["requests"])
            models_list.append(
                {
                    "model_name": s["model_name"],
                    "requests": s["requests"],
                    "avg_latency_ms": round(s["total_latency_ms"] / reqs, 1),
                    "success_rate": round((s["successes"] / reqs) * 100, 1),
                    "failure_rate": round((s["failures"] / reqs) * 100, 1),
                    "fallback_count": s["fallbacks"],
                    "prompt_tokens": s["prompt_tokens"],
                    "completion_tokens": s["completion_tokens"],
                    "actual_cost_usd": (
                        round(float(s["actual_cost_usd"]), 6) if s["has_cost"] else None
                    ),
                }
            )
        models_list.sort(key=lambda x: x["requests"], reverse=True)
        most_used = models_list[0]["model_name"] if models_list else self.settings.OPENROUTER_MODEL
        return {"most_used_model": most_used, "models": models_list}

    def get_system_health(self) -> dict[str, Any]:
        start_dt, end_dt = resolve_date_range("7d")
        logs = self._fetch_usage_logs(start_dt, end_dt)

        ffmpeg_ok = True
        try:
            get_ffmpeg_binary()
        except FFmpegUnavailableError:
            ffmpeg_ok = False

        supabase_ok = self.supabase_service.check_configured()
        openrouter_ok = bool(self.settings.OPENROUTER_API_KEY)

        ai_failures = sum(1 for r in logs if r.get("status") == "failed")
        rate_limit_failures = sum(
            1 for r in logs if r.get("error_category") == "rate_limit"
        )
        video_errors = sum(
            1
            for r in logs
            if r.get("status") == "failed" and "video" in str(r.get("input_type") or "")
        )
        latencies = [int(r.get("latency_ms") or 0) for r in logs if r.get("latency_ms")]
        avg_latency = round(sum(latencies) / len(latencies), 1) if latencies else 0.0

        return {
            "fastapi_status": "ok",
            "readiness": "ready" if (supabase_ok and openrouter_ok) else "degraded",
            "supabase_connected": supabase_ok,
            "openrouter_configured": openrouter_ok,
            "ffmpeg_available": ffmpeg_ok,
            "ai_api_failures_7d": ai_failures,
            "rate_limit_failures_7d": rate_limit_failures,
            "video_errors_7d": video_errors,
            "avg_response_latency_ms": avg_latency,
        }

    def get_activity_logs(
        self,
        range_key: str = "7d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        status_filter: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> dict[str, Any]:
        start_dt, end_dt = resolve_date_range(range_key, start_date, end_date)
        logs = self._fetch_usage_logs(start_dt, end_dt)
        if status_filter in ("success", "failed"):
            logs = [r for r in logs if r.get("status") == status_filter]
        total = len(logs)
        start_idx = (page - 1) * page_size
        return {
            "items": logs[start_idx : start_idx + page_size],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
