"""
services/event_service.py
──────────────────────────
Centralized, typed event logging service.

Replaces the ad-hoc string-based event_log.py with:
  • EventType enum — exhaustive typed event names
  • EventService.log() — the single entry point for all event logging
  • EventService.query() — filtered event retrieval

Every module imports EventType and calls EventService.log() — no more
raw string event types scattered across the codebase.

Usage:
    from services.event_service import EventService, EventType

    await EventService.log(
        db,
        EventType.EMAIL_DRAFTED,
        payload={"draft_id": "...", "to": ["..."]},
        weight=5,
    )
"""

from __future__ import annotations

import json
import logging
from enum import StrEnum
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.event import Event

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────
# Event Type Enum
# ─────────────────────────────────────────

class EventType(StrEnum):
    """
    Exhaustive list of typed events in the Virtual EA system.

    StrEnum means EventType.EMAIL_DRAFTED == "EMAIL_DRAFTED" — safe to store
    directly in the database event_type column without conversion.
    """

    # Email events
    EMAIL_DRAFTED          = "EMAIL_DRAFTED"
    EMAIL_SENT             = "EMAIL_SENT"
    EMAIL_DRAFT_FAILED     = "EMAIL_DRAFT_FAILED"

    # Meeting / Calendar events
    MEETING_CREATED        = "MEETING_CREATED"
    MEETING_UPDATED        = "MEETING_UPDATED"
    MEETING_CANCELLED      = "MEETING_CANCELLED"

    # Approval events
    APPROVAL_REQUESTED     = "APPROVAL_REQUESTED"
    APPROVAL_APPROVED      = "APPROVAL_APPROVED"
    APPROVAL_REJECTED      = "APPROVAL_REJECTED"
    APPROVAL_EXPIRED       = "APPROVAL_EXPIRED"

    # Workflow events
    WORKFLOW_STARTED       = "WORKFLOW_STARTED"
    WORKFLOW_COMPLETED     = "WORKFLOW_COMPLETED"
    WORKFLOW_FAILED        = "WORKFLOW_FAILED"

    # System events (retained from Week 1)
    HEALTH_STATE_CHANGE    = "HEALTH_STATE_CHANGE"
    MAIL_DRAFT             = "MAIL_DRAFT"        # legacy Week 1 event
    MAIL_APPROVED          = "MAIL_APPROVED"     # legacy Week 1 event


# ─────────────────────────────────────────
# Event Service
# ─────────────────────────────────────────

class EventService:
    """Static service class for event log operations."""

    @staticmethod
    async def log(
        db:           AsyncSession,
        event_type:   EventType | str,
        payload:      dict[str, Any] | str | None = None,
        weight:       int = 0,
        status:       str = "pending",
    ) -> Event:
        """
        Persist an event to the event log.

        Args:
            db         — active database session
            event_type — EventType enum member (or raw string for legacy compat)
            payload    — dict (auto-serialized to JSON) or raw string
            weight     — priority weight for inbox scoring / frontend display
            status     — initial status (default "pending")

        Returns:
            Persisted Event ORM object
        """
        payload_str: str | None = None
        if isinstance(payload, dict):
            payload_str = json.dumps(payload)
        elif isinstance(payload, str):
            payload_str = payload

        event = Event(
            event_type=str(event_type),
            payload=payload_str,
            status=status,
            event_weight=weight,
        )
        db.add(event)
        await db.commit()
        await db.refresh(event)

        logger.info(
            "Event logged: type=%s weight=%d id=%d",
            event.event_type,
            event.event_weight,
            event.id,
        )
        return event

    @staticmethod
    async def query(
        db:          AsyncSession,
        event_type:  EventType | str | None = None,
        limit:       int = 50,
        min_weight:  int | None = None,
    ) -> list[Event]:
        """
        Query the event log with optional filters.

        Args:
            db         — active database session
            event_type — filter to a specific event type (optional)
            limit      — max rows (default 50)
            min_weight — only return events with weight >= this value (optional)

        Returns:
            list of Event ORM objects, newest first
        """
        stmt = select(Event).order_by(Event.created_at.desc())

        if event_type is not None:
            stmt = stmt.where(Event.event_type == str(event_type))

        if min_weight is not None:
            stmt = stmt.where(Event.event_weight >= min_weight)

        stmt = stmt.limit(limit)
        result = await db.execute(stmt)
        return list(result.scalars())
