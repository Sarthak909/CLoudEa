"""
services/preference_service.py
───────────────────────────────
Contact and ContactPreference CRUD service.

Design note: Contact.email is unique-indexed. When the Microsoft Graph developer
delivers their implementation, they can look up contacts by email to fetch
Graph user profiles and populate contact records automatically.

Usage:
    contact, pref = await PreferenceService.create(db, contact_data, pref_data)
    pref = await PreferenceService.get(db, contact_id=1)
    pref = await PreferenceService.update(db, contact_id=1, updates={...})
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.exceptions import NotFoundError, ConflictError
from models.contact import Contact, ContactPreference
from schemas.contact import ContactCreate, PreferenceCreate, PreferenceUpdate

logger = logging.getLogger(__name__)


class PreferenceService:
    """Static service for contact preference operations."""

    @staticmethod
    async def create(
        db:       AsyncSession,
        contact:  ContactCreate,
        pref:     PreferenceCreate | None = None,
    ) -> tuple[Contact, ContactPreference | None]:
        """
        Create a Contact and optionally its ContactPreference.

        Raises:
            ConflictError if a contact with the same email already exists
        """
        # Check for duplicate email
        existing = await db.execute(
            select(Contact).where(Contact.email == contact.email)
        )
        if existing.scalar_one_or_none():
            raise ConflictError(f"Contact with email '{contact.email}' already exists.")

        new_contact = Contact(
            name=contact.name,
            email=contact.email,
            timezone=contact.timezone,
        )
        db.add(new_contact)
        await db.commit()
        await db.refresh(new_contact)

        new_pref: ContactPreference | None = None
        if pref is not None:
            new_pref = ContactPreference(
                contact_id=new_contact.id,
                preferred_tone=pref.preferred_tone,
                preferred_meeting_platform=pref.preferred_meeting_platform,
                preferred_meeting_time=pref.preferred_meeting_time,
                notes=pref.notes,
            )
            db.add(new_pref)
            await db.commit()
            await db.refresh(new_pref)

        logger.info("Contact created id=%d email=%s", new_contact.id, new_contact.email)
        return new_contact, new_pref

    @staticmethod
    async def get_preference(
        db:         AsyncSession,
        contact_id: int,
    ) -> ContactPreference:
        """
        Get ContactPreference by contact_id.

        Raises:
            NotFoundError if preference doesn't exist
        """
        result = await db.execute(
            select(ContactPreference)
            .where(ContactPreference.contact_id == contact_id)
        )
        pref = result.scalar_one_or_none()
        if pref is None:
            raise NotFoundError("ContactPreference", contact_id)
        return pref

    @staticmethod
    async def update_preference(
        db:         AsyncSession,
        contact_id: int,
        updates:    PreferenceUpdate,
    ) -> ContactPreference:
        """
        Update an existing ContactPreference (PATCH semantics — None fields ignored).

        Raises:
            NotFoundError if preference doesn't exist
        """
        pref = await PreferenceService.get_preference(db, contact_id)

        # Only update fields that were explicitly provided (non-None)
        update_data = updates.model_dump(exclude_none=True)
        for field, value in update_data.items():
            setattr(pref, field, value)

        await db.commit()
        await db.refresh(pref)
        logger.info("ContactPreference updated contact_id=%d fields=%s", contact_id, list(update_data.keys()))
        return pref

    @staticmethod
    async def get_contact_with_preference(
        db:         AsyncSession,
        contact_id: int,
    ) -> Contact:
        """
        Load Contact + ContactPreference eagerly (for API response).

        Raises:
            NotFoundError if contact doesn't exist
        """
        result = await db.execute(
            select(Contact)
            .options(selectinload(Contact.preference))
            .where(Contact.id == contact_id)
        )
        contact = result.scalar_one_or_none()
        if contact is None:
            raise NotFoundError("Contact", contact_id)
        return contact
