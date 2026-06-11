"""
schemas/contact.py
──────────────────
Pydantic v2 schemas for Contact and ContactPreference endpoints.
"""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


# ── Contact ───────────────────────────────────────────────────────────────────

class ContactCreate(BaseModel):
    name:     str     = Field(..., min_length=1, max_length=255)
    email:    EmailStr
    timezone: str | None = Field(None, max_length=64, examples=["Asia/Kolkata"])


class ContactOut(BaseModel):
    id:         int
    name:       str
    email:      str
    timezone:   str | None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── ContactPreference ──────────────────────────────────────────────────────────

class PreferenceCreate(BaseModel):
    contact_id:                 int
    preferred_tone:             str | None = Field(None, max_length=64, examples=["formal", "friendly"])
    preferred_meeting_platform: str | None = Field(None, max_length=64, examples=["Teams", "Zoom", "Google Meet"])
    preferred_meeting_time:     str | None = Field(None, max_length=128, examples=["Mornings 9-11am IST"])
    notes:                      str | None = None


class PreferenceUpdate(BaseModel):
    preferred_tone:             str | None = None
    preferred_meeting_platform: str | None = None
    preferred_meeting_time:     str | None = None
    notes:                      str | None = None


class PreferenceOut(BaseModel):
    id:                         int
    contact_id:                 int
    preferred_tone:             str | None
    preferred_meeting_platform: str | None
    preferred_meeting_time:     str | None
    notes:                      str | None

    model_config = {"from_attributes": True}


class ContactWithPreferenceOut(BaseModel):
    contact:    ContactOut
    preference: PreferenceOut | None

    model_config = {"from_attributes": True}
