"""
models/contact.py
─────────────────
ORM models for Contact and ContactPreference.

Relationship: one Contact → one ContactPreference (one-to-one, optional).

The `timezone` field stores IANA timezone strings (e.g. "Asia/Kolkata").
The `preferred_meeting_platform` stores arbitrary strings so the
Playwright/automation developer can map them to their tool of choice.
"""

from __future__ import annotations

from datetime import datetime, UTC
from sqlalchemy import String, DateTime, Text, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base


class Contact(Base):
    __tablename__ = "contacts"

    id:         Mapped[int]           = mapped_column(primary_key=True)
    name:       Mapped[str]           = mapped_column(String(255), nullable=False)
    email:      Mapped[str]           = mapped_column(String(255), nullable=False, unique=True, index=True)
    timezone:   Mapped[str | None]    = mapped_column(String(64))
    created_at: Mapped[datetime]      = mapped_column(
        DateTime, default=lambda: datetime.now(UTC)
    )

    # Relationship — loaded lazily by default
    preference: Mapped["ContactPreference | None"] = relationship(
        "ContactPreference", back_populates="contact", uselist=False
    )


class ContactPreference(Base):
    __tablename__ = "contact_preferences"

    id:                       Mapped[int]        = mapped_column(primary_key=True)
    contact_id:               Mapped[int]        = mapped_column(
        Integer, ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    preferred_tone:           Mapped[str | None] = mapped_column(String(64))
    preferred_meeting_platform: Mapped[str | None] = mapped_column(String(64))
    preferred_meeting_time:   Mapped[str | None] = mapped_column(String(128))
    notes:                    Mapped[str | None] = mapped_column(Text)

    contact: Mapped["Contact"] = relationship("Contact", back_populates="preference")
