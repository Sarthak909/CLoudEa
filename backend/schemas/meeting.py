"""
schemas/meeting.py
──────────────────
Pydantic v2 schemas for Calendar/Meeting endpoints.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class MeetingRequest(BaseModel):
    title:        str           = Field(..., min_length=1, max_length=255)
    start_time:   datetime | None = None
    end_time:     datetime | None = None
    attendees:    list[str]     = Field(default_factory=list)
    duration_min: int           = Field(30, ge=5, le=480)


class MeetingOut(BaseModel):
    id:          int
    title:       str
    start_time:  datetime | None
    end_time:    datetime | None
    status:      str
    external_id: str | None
    created_at:  datetime

    model_config = {"from_attributes": True}


class ConflictCheckRequest(BaseModel):
    start_time: datetime
    end_time:   datetime
    attendees:  list[str] = Field(default_factory=list)


class ConflictCheckResult(BaseModel):
    has_conflicts: bool
    conflicts:     list[dict]  # list of conflicting slot descriptors (mock or Graph)
    suggested_slots: list[dict]  # alternative free slots


class ScheduleResponse(BaseModel):
    meeting_id:   int
    run_id:       int
    status:       str
    approval_id:  int | None
    mock_slot:    dict | None = None
