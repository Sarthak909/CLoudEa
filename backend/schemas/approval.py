"""
schemas/approval.py
───────────────────
Pydantic v2 schemas for Approval workflow endpoints.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


ApprovalStatus = Literal["pending", "approved", "rejected", "expired"]
DecisionValue  = Literal["approved", "rejected"]


class ApprovalRequest(BaseModel):
    workflow_type: str  = Field(..., min_length=1, max_length=64, examples=["email_draft", "calendar_schedule"])
    payload:       dict = Field(default_factory=dict)


class ApprovalDecision(BaseModel):
    approval_id: int
    decision:    DecisionValue
    notes:       str | None = None


class ApprovalOut(BaseModel):
    id:            int
    workflow_type: str
    status:        ApprovalStatus
    payload:       str | None   # JSON string — parse client-side
    created_at:    datetime
    approved_at:   datetime | None

    model_config = {"from_attributes": True}
