"""
api/events.py
──────────────
Event log query API.

GET /events — query the typed event log

Integration points:
  • Frontend developer:
      - Build an activity feed: GET /events?limit=20
      - Filter by type: GET /events?type=EMAIL_DRAFTED
      - Show only high-priority: GET /events?min_weight=5
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas.event import EventOut
from services.event_service import EventService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=list[EventOut])
async def list_events(
    db:         AsyncSession = Depends(get_db),
    limit:      int          = Query(50, ge=1, le=500),
    type:       str | None   = Query(None, description="Filter by event_type (e.g. EMAIL_DRAFTED)"),
    min_weight: int | None   = Query(None, description="Minimum event_weight"),
) -> list[EventOut]:
    """
    Query the event log.

    Query params:
        limit      — max results (default 50, max 500)
        type       — filter to a specific EventType string
        min_weight — only return events with weight >= value
    """
    events = await EventService.query(
        db,
        event_type = type,
        limit      = limit,
        min_weight = min_weight,
    )
    return [EventOut.model_validate(e) for e in events]
