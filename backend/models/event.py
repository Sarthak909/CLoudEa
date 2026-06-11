"""
models/event.py  (extended from Week 1)
────────────────────────────────────────
Added `event_weight` column — allows downstream consumers (inbox scoring,
LangGraph context, frontend priority display) to attach a numeric weight
to any event without schema migration of the core log table.

Backward-compatible: existing rows will have event_weight = 0 (default).
"""

from sqlalchemy import String, DateTime, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, UTC
from database import Base


class Event(Base):
    __tablename__ = "events"

    id:           Mapped[int]      = mapped_column(primary_key=True)
    event_type:   Mapped[str]      = mapped_column(String(64), index=True)
    payload:      Mapped[str | None] = mapped_column(Text)
    status:       Mapped[str]      = mapped_column(String(32), default="pending")
    event_weight: Mapped[int]      = mapped_column(Integer, default=0)
    created_at:   Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), index=True
    )
