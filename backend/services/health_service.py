"""
services/health_service.py
───────────────────────────
Comprehensive system health monitoring service.

GET /health        — quick check (existing, from routers/health.py)
GET /health/full   — this service's deep check

Checks:
  1. database      — execute a trivial SELECT 1
  2. ollama        — reuse existing check_ollama()
  3. scheduler     — verify APScheduler is running
  4. registry      — which providers are registered
  5. providers     — call health_check() on each registered provider

Each check is independent — a failure in one doesn't prevent others.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from core.registry import ProviderRegistry
from services.ollama import check_ollama
from services.scheduler import get_scheduler

logger = logging.getLogger(__name__)


async def _check_database(db: AsyncSession) -> dict[str, Any]:
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception as e:
        logger.error("Database health check failed: %s", e)
        return {"status": "error", "detail": str(e)}


async def _check_ollama() -> dict[str, Any]:
    try:
        ok = await check_ollama()
        return {"status": "ok" if ok else "offline"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}


async def _check_scheduler() -> dict[str, Any]:
    try:
        scheduler = get_scheduler()
        running = scheduler.running
        jobs = [j.id for j in scheduler.get_jobs()] if running else []
        return {
            "status": "ok" if running else "stopped",
            "jobs":   jobs,
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}


async def _check_providers() -> dict[str, Any]:
    registry_status = ProviderRegistry.status()
    provider_health: dict[str, Any] = {}

    # Email provider health check
    try:
        ep = ProviderRegistry.get_email_provider()
        ok = await ep.health_check()
        provider_health["email"] = {"provider": type(ep).__name__, "status": "ok" if ok else "unhealthy"}
    except Exception as e:
        provider_health["email"] = {"status": "not_registered", "detail": str(e)}

    # Calendar provider health check
    try:
        cp = ProviderRegistry.get_calendar_provider()
        ok = await cp.health_check()
        provider_health["calendar"] = {"provider": type(cp).__name__, "status": "ok" if ok else "unhealthy"}
    except Exception as e:
        provider_health["calendar"] = {"status": "not_registered", "detail": str(e)}

    return {
        "registered": registry_status,
        "health":     provider_health,
    }


class HealthService:
    """System-wide health check aggregator."""

    @staticmethod
    async def full_check(db: AsyncSession) -> dict[str, Any]:
        """
        Run all health checks concurrently and aggregate results.

        Returns:
            {
                "overall": "ok" | "degraded" | "critical",
                "checks": {
                    "database":  {...},
                    "ollama":    {...},
                    "scheduler": {...},
                    "providers": {...},
                }
            }
        """
        db_check, ollama_check, scheduler_check, provider_check = await asyncio.gather(
            _check_database(db),
            _check_ollama(),
            _check_scheduler(),
            _check_providers(),
            return_exceptions=False,
        )

        checks = {
            "database":  db_check,
            "ollama":    ollama_check,
            "scheduler": scheduler_check,
            "providers": provider_check,
        }

        # Determine overall status
        critical_checks = [db_check, ollama_check, scheduler_check]
        if any(c.get("status") == "error" for c in critical_checks):
            overall = "critical"
        elif any(c.get("status") not in ("ok",) for c in critical_checks):
            overall = "degraded"
        else:
            overall = "ok"

        logger.info("Full health check complete: overall=%s", overall)
        return {"overall": overall, "checks": checks}
