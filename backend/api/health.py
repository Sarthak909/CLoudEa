"""
api/health.py  (Week 2 extension)
──────────────────────────────────
GET /health/full — deep system health check.

The existing GET /health in routers/health.py is preserved unchanged.
This router adds the /health/full endpoint via HealthService.

Integration points:
  • Frontend developer: show a detailed system status panel
  • DevOps: use /health/full for monitoring alerts
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from services.health_service import HealthService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/health", tags=["health"])


@router.get("/full")
async def full_health_check(db: AsyncSession = Depends(get_db)) -> dict:
    """
    Comprehensive system health check.

    Checks concurrently:
        database  — SELECT 1 roundtrip
        ollama    — GET /api/tags reachability
        scheduler — APScheduler running + registered jobs
        providers — registered provider names + individual health_check()

    Returns:
        overall: "ok" | "degraded" | "critical"
        checks:  per-component status details
    """
    return await HealthService.full_check(db)
