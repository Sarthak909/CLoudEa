"""
models/meeting.py
─────────────────
ORM model for Meeting.

Status lifecycle:
    proposed → confirmed → cancelled
              → rejected  (if approval denied)

`external_id` is reserved for the Microsoft Graph calendar event ID —
the Graph developer will populate this when their provider is registered.
"""

from __future__ import annotations

from datetime import datetime, UTC
from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class Meeting(Base):
    __tablename__ = "meetings"

    id:          Mapped[int]           = mapped_column(primary_key=True)
    title:       Mapped[str]           = mapped_column(String(255), nullable=False)
    start_time:  Mapped[datetime | None] = mapped_column(DateTime)
    end_time:    Mapped[datetime | None] = mapped_column(DateTime)
    # proposed | confirmed | cancelled | rejected
    status:      Mapped[str]           = mapped_column(String(32), default="proposed", index=True)
    # reserved for Microsoft Graph calendar event ID
    external_id: Mapped[str | None]    = mapped_column(String(255))
    created_at:  Mapped[datetime]      = mapped_column(
        DateTime, default=lambda: datetime.now(UTC)
    )
