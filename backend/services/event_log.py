"""
services/event_log.py  (Week 1 backward compatibility shim)
────────────────────────────────────────────────────────────
The original Week 1 functions are preserved here so existing callers
(routers/health.py, routers/mail.py) do NOT need to change.

Internally delegates to the new EventService.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from models.event import Event
from services.event_service import EventService


async def log_event(db: AsyncSession, event_type: str, payload: str | None = None) -> Event:
    """Week 1 compat: log a raw-string event. Use EventService.log() for new code."""
    return await EventService.log(db, event_type=event_type, payload=payload)


async def get_recent_events(db: AsyncSession, limit: int = 50) -> list[Event]:
    """Week 1 compat: get recent events. Use EventService.query() for new code."""
    return await EventService.query(db, limit=limit)
