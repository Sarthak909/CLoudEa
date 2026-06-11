"""
models/approval.py
──────────────────
ORM model for Approval records.

Status state machine:
    PENDING → APPROVED
    PENDING → REJECTED
    PENDING → EXPIRED  (set by a scheduled job when TTL exceeded)

`payload` stores a JSON string — the full context of what's being approved
(e.g., the email draft text, the meeting request body).

`workflow_type` is a free-form string matching the workflow that generated
this approval: "email_draft", "calendar_schedule", etc.
"""

from __future__ import annotations

from datetime import datetime, UTC
from sqlalchemy import String, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class Approval(Base):
    __tablename__ = "approvals"

    id:            Mapped[int]           = mapped_column(primary_key=True)
    workflow_type: Mapped[str]           = mapped_column(String(64), nullable=False, index=True)
    # pending | approved | rejected | expired
    status:        Mapped[str]           = mapped_column(String(32), default="pending", index=True)
    payload:       Mapped[str | None]    = mapped_column(Text)   # JSON-serialized context
    created_at:    Mapped[datetime]      = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), index=True
    )
    approved_at:   Mapped[datetime | None] = mapped_column(DateTime)
