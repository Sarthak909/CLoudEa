"""
api/email.py
─────────────
Email workflow API endpoints.

POST /email/draft   — create email draft (orchestrated through EmailService)

Integration points:
  • Frontend developer: POST body is {to, subject, body, tone}.
    Response is {draft_id, run_id, approval_id, status, provider}.
    Poll GET /approval/{approval_id} to observe approval state.

  • Microsoft Graph developer: swap MockEmailProvider → MicrosoftGraphEmailProvider
    in registry at startup. No changes needed here.

  • LangGraph developer: WorkflowAdapter in EmailService will route through
    your planner if registered. No changes needed here.
"""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from services.email_service import EmailService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/email", tags=["email"])


# ── Request / Response Schemas ─────────────────────────────────────────────────

class EmailDraftRequest(BaseModel):
    to:      list[EmailStr] = Field(..., min_length=1)
    subject: str            = Field(..., min_length=1, max_length=255)
    body:    str            = Field(..., min_length=1, max_length=8_000)
    tone:    str            = Field("professional", max_length=64)


class EmailDraftResponse(BaseModel):
    draft_id:    str
    run_id:      int
    approval_id: int
    status:      str
    provider:    str


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.post("/draft", response_model=EmailDraftResponse, status_code=201)
async def create_email_draft(
    body: EmailDraftRequest,
    db:   AsyncSession = Depends(get_db),
) -> EmailDraftResponse:
    """
    Create an email draft.

    Orchestrates the full email workflow:
      - Calls the registered EmailProvider (MockEmailProvider by default)
      - Creates a WorkflowRun record
      - Logs EMAIL_DRAFTED event
      - Creates an Approval record (PENDING)

    Returns:
        draft_id    — unique identifier for the draft
        run_id      — WorkflowRun database ID
        approval_id — Approval database ID (poll for user decision)
        status      — "created"
        provider    — which EmailProvider handled this
    """
    result = await EmailService.create_draft(
        db      = db,
        to      = [str(addr) for addr in body.to],
        subject = body.subject,
        body    = body.body,
        tone    = body.tone,
    )
    return EmailDraftResponse(**result)
