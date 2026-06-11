"""
api/approval.py
────────────────
Approval workflow API endpoints.

POST /approval/request    — create an approval record (PENDING)
POST /approval/decision   — approve or reject
GET  /approval/{id}       — fetch approval record (frontend polls this)
GET  /approval/pending    — list all pending approvals

Integration points:
  • Frontend developer:
      - After receiving approval_id from /email/draft or /calendar/schedule,
        render an approval card and call POST /approval/decision on user action.
      - Poll GET /approval/{id} to get updated status.
      - GET /approval/pending to build an approval queue UI.

  • LangGraph developer:
      - Create approvals programmatically via POST /approval/request
        when an agent plan requires human-in-the-loop confirmation.
"""

from __future__ import annotations

import logging
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas.approval import ApprovalOut
from services.approval_service import ApprovalService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/approval", tags=["approval"])


# ── Request Schemas ────────────────────────────────────────────────────────────

class ApprovalRequestBody(BaseModel):
    workflow_type: str  = Field(..., min_length=1, max_length=64)
    payload:       dict = Field(default_factory=dict)


class ApprovalDecisionBody(BaseModel):
    approval_id: int
    decision:    Literal["approved", "rejected"]
    notes:       str | None = None


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.post("/request", response_model=ApprovalOut, status_code=201)
async def request_approval(
    body: ApprovalRequestBody,
    db:   AsyncSession = Depends(get_db),
) -> ApprovalOut:
    """
    Create an approval record in PENDING state.

    Can be called by any workflow that requires human-in-the-loop confirmation.
    Also called automatically by EmailService and CalendarService.
    """
    approval = await ApprovalService.create(
        db            = db,
        workflow_type = body.workflow_type,
        payload       = body.payload,
    )
    return ApprovalOut.model_validate(approval)


@router.post("/decision", response_model=ApprovalOut)
async def decide_approval(
    body: ApprovalDecisionBody,
    db:   AsyncSession = Depends(get_db),
) -> ApprovalOut:
    """
    Apply an approval decision.

    Transitions:
        PENDING → APPROVED  (decision="approved")
        PENDING → REJECTED  (decision="rejected")

    Raises 409 if the approval is not in PENDING state.
    """
    approval = await ApprovalService.decide(
        db          = db,
        approval_id = body.approval_id,
        decision    = body.decision,
    )
    return ApprovalOut.model_validate(approval)


@router.get("/pending", response_model=list[ApprovalOut])
async def list_pending_approvals(
    db: AsyncSession = Depends(get_db),
) -> list[ApprovalOut]:
    """
    Return all approvals currently in PENDING state, oldest first.

    Use this to build an approval queue UI.
    """
    approvals = await ApprovalService.list_pending(db)
    return [ApprovalOut.model_validate(a) for a in approvals]


@router.get("/{approval_id}", response_model=ApprovalOut)
async def get_approval(
    approval_id: int,
    db:          AsyncSession = Depends(get_db),
) -> ApprovalOut:
    """
    Fetch an approval record by ID.

    Frontend: poll this endpoint after creating a workflow to observe state changes.
    """
    approval = await ApprovalService.get(db, approval_id)
    return ApprovalOut.model_validate(approval)
