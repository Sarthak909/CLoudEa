"""
api/contacts.py
────────────────
Contact preference management API.

POST /contacts/preferences              — create contact + preference
GET  /contacts/preferences/{contact_id} — get preference
PUT  /contacts/preferences/{contact_id} — update preference (PATCH semantics)

Integration points:
  • Frontend developer:
      - Render a contact card with communication preferences
      - Show preferred tone, platform, time in scheduling UI

  • Microsoft Graph developer:
      - Look up contacts by email in the Graph directory
      - Pre-populate contact records using Graph People API
      - The email field is unique-indexed for fast lookup
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas.contact import (
    ContactCreate,
    PreferenceCreate,
    PreferenceOut,
    PreferenceUpdate,
    ContactWithPreferenceOut,
    ContactOut,
)
from services.preference_service import PreferenceService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/contacts", tags=["contacts"])


# ── Combined create request ───────────────────────────────────────────────────

class CreateContactPreferenceRequest(BaseModel):
    name:                       str           = Field(..., min_length=1, max_length=255)
    email:                      EmailStr
    timezone:                   str | None    = Field(None, max_length=64)
    preferred_tone:             str | None    = None
    preferred_meeting_platform: str | None    = None
    preferred_meeting_time:     str | None    = None
    notes:                      str | None    = None


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/preferences", status_code=201)
async def create_contact_with_preference(
    body: CreateContactPreferenceRequest,
    db:   AsyncSession = Depends(get_db),
) -> dict:
    """
    Create a contact and their communication preferences in one call.

    Returns the created contact and preference objects.
    Raises 409 if a contact with the same email already exists.
    """
    contact_data = ContactCreate(
        name=body.name, email=body.email, timezone=body.timezone
    )
    pref_data = PreferenceCreate(
        contact_id=0,  # will be set by service after contact creation
        preferred_tone=body.preferred_tone,
        preferred_meeting_platform=body.preferred_meeting_platform,
        preferred_meeting_time=body.preferred_meeting_time,
        notes=body.notes,
    )

    contact, pref = await PreferenceService.create(db, contact_data, pref_data)

    return {
        "contact":    ContactOut.model_validate(contact).model_dump(),
        "preference": PreferenceOut.model_validate(pref).model_dump() if pref else None,
    }


@router.get("/preferences/{contact_id}", response_model=PreferenceOut)
async def get_contact_preference(
    contact_id: int,
    db:         AsyncSession = Depends(get_db),
) -> PreferenceOut:
    """
    Get communication preferences for a contact.

    Raises 404 if no preference record exists.
    """
    pref = await PreferenceService.get_preference(db, contact_id)
    return PreferenceOut.model_validate(pref)


@router.put("/preferences/{contact_id}", response_model=PreferenceOut)
async def update_contact_preference(
    contact_id: int,
    body:       PreferenceUpdate,
    db:         AsyncSession = Depends(get_db),
) -> PreferenceOut:
    """
    Update communication preferences (PATCH semantics — omitted fields unchanged).

    Raises 404 if the preference record doesn't exist.
    """
    pref = await PreferenceService.update_preference(db, contact_id, body)
    return PreferenceOut.model_validate(pref)
