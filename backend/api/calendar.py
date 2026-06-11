"""
api/calendar.py
────────────────
Calendar workflow API endpoints.

POST /calendar/schedule   — schedule a meeting
POST /calendar/conflicts  — check for calendar conflicts

Integration points:
  • Frontend developer:
      - POST /calendar/schedule → {meeting_id, run_id, approval_id, status, mock_slot}
      - Poll GET /approval/{approval_id} for confirmation state
      - POST /calendar/conflicts for free-slot suggestions in scheduling UI

  • Microsoft Graph developer:
      - Swap MockCalendarProvider → MicrosoftGraphCalendarProvider in registry
      - No endpoint changes needed

  • LangGraph developer:
      - WorkflowAdapter in CalendarService routes through planner if registered
"""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from services.calendar_service import CalendarService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/calendar", tags=["calendar"])


# ── Request / Response Schemas ─────────────────────────────────────────────────

class ScheduleRequest(BaseModel):
    title:        str              = Field(..., min_length=1, max_length=255)
    start_time:   datetime | None = None
    end_time:     datetime | None = None
    attendees:    list[str]       = Field(default_factory=list)
    duration_min: int             = Field(30, ge=5, le=480)


class ScheduleResponse(BaseModel):
    meeting_id:  int
    run_id:      int
    approval_id: int
    status:      str
    mock_slot:   dict | None = None


class ConflictRequest(BaseModel):
    start_time: datetime
    end_time:   datetime
    attendees:  list[str] = Field(default_factory=list)


class ConflictResponse(BaseModel):
    has_conflicts:   bool
    conflicts:       list[dict]
    suggested_slots: list[dict]


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.post("/schedule", response_model=ScheduleResponse, status_code=201)
async def schedule_meeting(
    body: ScheduleRequest,
    db:   AsyncSession = Depends(get_db),
) -> ScheduleResponse:
    """
    Schedule a meeting.

    If start_time / end_time are omitted, the calendar provider will
    find the next available free slot (mock or real via Graph API).

    Returns:
        meeting_id  — Meeting database ID
        run_id      — WorkflowRun database ID
        approval_id — Approval record ID (poll for confirmation)
        status      — "scheduled"
        mock_slot   — if start/end were auto-resolved, the selected slot details
    """
    result = await CalendarService.schedule_meeting(
        db           = db,
        title        = body.title,
        start_time   = body.start_time,
        end_time     = body.end_time,
        attendees    = body.attendees,
        duration_min = body.duration_min,
    )
    return ScheduleResponse(**result)


@router.post("/conflicts", response_model=ConflictResponse)
async def check_conflicts(
    body: ConflictRequest,
    db:   AsyncSession = Depends(get_db),
) -> ConflictResponse:
    """
    Check for calendar conflicts in a time range.

    Returns:
        has_conflicts    — True if any conflicts found
        conflicts        — list of conflicting event descriptors
        suggested_slots  — alternative free slots from the provider
    """
    result = await CalendarService.check_conflicts(
        db        = db,
        start     = body.start_time,
        end       = body.end_time,
        attendees = body.attendees,
    )
    return ConflictResponse(**result)
