"""
providers/calendar_provider.py
───────────────────────────────
Abstract base class for calendar providers + mock implementation.

Integration instructions (Microsoft Graph developer):
──────────────────────────────────────────────────────
1. Create: backend/providers/graph_calendar_provider.py
2. Implement:
       class MicrosoftGraphCalendarProvider(CalendarProvider):
           async def schedule_meeting(self, ...) -> CalendarEvent: ...
           async def check_conflicts(self, ...) -> list[CalendarConflict]: ...
           async def find_free_slots(self, ...) -> list[TimeSlot]: ...
           async def cancel_meeting(self, ...) -> bool: ...
3. In main.py lifespan:
       from providers.graph_calendar_provider import MicrosoftGraphCalendarProvider
       ProviderRegistry.register_calendar_provider(
           MicrosoftGraphCalendarProvider(token=graph_token)
       )
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta, UTC

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────
# Shared Data Classes
# ─────────────────────────────────────────

@dataclass
class TimeSlot:
    """A free or busy time slot."""
    start: datetime
    end:   datetime
    label: str = ""


@dataclass
class CalendarConflict:
    """An existing event that conflicts with a requested slot."""
    event_id:  str
    title:     str
    start:     datetime
    end:       datetime
    attendees: list[str] = field(default_factory=list)


@dataclass
class CalendarEvent:
    """A calendar event created or retrieved from the provider."""
    event_id:   str
    title:      str
    start:      datetime
    end:        datetime
    attendees:  list[str]
    status:     str = "confirmed"
    provider:   str = "unknown"
    join_url:   str | None = None


# ─────────────────────────────────────────
# Abstract Base Class
# ─────────────────────────────────────────

class CalendarProvider(ABC):
    """
    Abstract interface for calendar operations.

    Implement this class to connect to any calendar backend
    (Microsoft Graph, Google Calendar, CalDAV, etc.).
    """

    @abstractmethod
    async def schedule_meeting(
        self,
        title:     str,
        start:     datetime,
        end:       datetime,
        attendees: list[str],
    ) -> CalendarEvent:
        """
        Create a calendar event / meeting invite.

        Args:
            title     — event title
            start     — start datetime (timezone-aware preferred)
            end       — end datetime
            attendees — list of attendee email addresses

        Returns:
            CalendarEvent with provider-assigned event_id
        """
        raise NotImplementedError

    @abstractmethod
    async def check_conflicts(
        self,
        start:     datetime,
        end:       datetime,
        attendees: list[str] | None = None,
    ) -> list[CalendarConflict]:
        """
        Check for calendar conflicts in the given time range.

        Args:
            start     — range start
            end       — range end
            attendees — optional list of attendees to check

        Returns:
            list of CalendarConflict (empty = no conflicts)
        """
        raise NotImplementedError

    @abstractmethod
    async def find_free_slots(
        self,
        duration_min: int,
        attendees:    list[str],
        search_days:  int = 3,
    ) -> list[TimeSlot]:
        """
        Find available meeting slots for the given attendees.

        Args:
            duration_min — desired meeting duration in minutes
            attendees    — list of attendees to check availability for
            search_days  — number of business days to search ahead

        Returns:
            list of TimeSlot (free windows), ordered by preference
        """
        raise NotImplementedError

    @abstractmethod
    async def cancel_meeting(self, event_id: str) -> bool:
        """
        Cancel an existing calendar event.

        Args:
            event_id — the provider event_id from CalendarEvent

        Returns:
            True if cancelled successfully
        """
        raise NotImplementedError

    @abstractmethod
    async def health_check(self) -> bool:
        """Verify the provider is reachable and authenticated."""
        raise NotImplementedError


# ─────────────────────────────────────────
# Mock Implementation
# ─────────────────────────────────────────

class MockCalendarProvider(CalendarProvider):
    """
    Mock calendar provider for development and testing.

    Returns realistic deterministic data. No external calls.
    """

    async def schedule_meeting(
        self,
        title:     str,
        start:     datetime,
        end:       datetime,
        attendees: list[str],
    ) -> CalendarEvent:
        import uuid
        event_id = f"mock_event_{uuid.uuid4().hex[:8]}"
        logger.info("[MockCalendarProvider] schedule_meeting title=%r attendees=%s", title, attendees)
        return CalendarEvent(
            event_id=event_id,
            title=title,
            start=start,
            end=end,
            attendees=attendees,
            status="confirmed",
            provider="MockCalendarProvider",
            join_url="https://teams.microsoft.com/mock-join-link",
        )

    async def check_conflicts(
        self,
        start:     datetime,
        end:       datetime,
        attendees: list[str] | None = None,
    ) -> list[CalendarConflict]:
        logger.info("[MockCalendarProvider] check_conflicts %s → %s", start, end)
        # Mock: no conflicts (clean calendar)
        return []

    async def find_free_slots(
        self,
        duration_min: int,
        attendees:    list[str],
        search_days:  int = 3,
    ) -> list[TimeSlot]:
        logger.info("[MockCalendarProvider] find_free_slots duration=%dmin attendees=%s", duration_min, attendees)
        now = datetime.now(UTC)
        # Return 3 mock slots across the next few days
        slots = []
        for day_offset in range(1, search_days + 1):
            slot_start = now.replace(hour=10, minute=0, second=0, microsecond=0) + timedelta(days=day_offset)
            slot_end   = slot_start + timedelta(minutes=duration_min)
            slots.append(TimeSlot(
                start=slot_start,
                end=slot_end,
                label=f"Day +{day_offset}, 10:00 AM",
            ))
        return slots

    async def cancel_meeting(self, event_id: str) -> bool:
        logger.info("[MockCalendarProvider] cancel_meeting event_id=%s (mock)", event_id)
        return True

    async def health_check(self) -> bool:
        return True
