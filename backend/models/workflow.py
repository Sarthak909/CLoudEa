"""
models/workflow.py
──────────────────
ORM model for WorkflowRun.

A WorkflowRun is created at the start of any multi-step orchestrated
operation (email draft, calendar schedule, etc.) and updated when it
completes or fails.

Status lifecycle:
    running → completed
    running → failed

`error_message` is populated on failure for debugging without log diving.
"""

from __future__ import annotations

from datetime import datetime, UTC
from sqlalchemy import String, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id:            Mapped[int]           = mapped_column(primary_key=True)
    workflow_name: Mapped[str]           = mapped_column(String(128), nullable=False, index=True)
    # running | completed | failed
    status:        Mapped[str]           = mapped_column(String(32), default="running", index=True)
    error_message: Mapped[str | None]    = mapped_column(Text)
    started_at:    Mapped[datetime]      = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), index=True
    )
    completed_at:  Mapped[datetime | None] = mapped_column(DateTime)
