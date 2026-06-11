import logging
from datetime import datetime, timedelta, UTC
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import delete, select, func
from database import SessionLocal
from models.event import Event

logger = logging.getLogger(__name__)
_scheduler = AsyncIOScheduler()

_RETENTION_DAYS = 30
_MAX_ROWS = 5_000


async def _heartbeat() -> None:
    logger.debug("Scheduler heartbeat")


async def _prune_events() -> None:
    """
    Runs every 6 hours. Deletes events older than _RETENTION_DAYS and
    caps the table at _MAX_ROWS by removing the oldest excess rows first.
    """
    cutoff = datetime.now(UTC) - timedelta(days=_RETENTION_DAYS)
    async with SessionLocal() as db:
        age_result = await db.execute(
            delete(Event).where(Event.created_at < cutoff)
        )
        age_deleted = age_result.rowcount

        count_result = await db.execute(select(func.count()).select_from(Event))
        total = count_result.scalar_one()
        cap_deleted = 0
        if total > _MAX_ROWS:
            overflow = total - _MAX_ROWS
            oldest = await db.execute(
                select(Event.id).order_by(Event.created_at.asc()).limit(overflow)
            )
            ids_to_delete = [row[0] for row in oldest]
            cap_result = await db.execute(
                delete(Event).where(Event.id.in_(ids_to_delete))
            )
            cap_deleted = cap_result.rowcount

        await db.commit()

    if age_deleted or cap_deleted:
        logger.info(
            "Events pruned: %d by age (>%d days), %d by row cap (>%d rows)",
            age_deleted, _RETENTION_DAYS, cap_deleted, _MAX_ROWS,
        )


async def _expire_stale_approvals() -> None:
    """
    Runs every hour. Expires PENDING approvals older than 24 hours.
    Delegates to ApprovalService to keep state machine logic centralised.
    """
    from services.approval_service import ApprovalService
    async with SessionLocal() as db:
        count = await ApprovalService.expire_stale(db)
        if count:
            logger.info("Expired %d stale approvals via scheduler", count)


async def start_scheduler() -> None:
    _scheduler.add_job(_heartbeat,               "interval", minutes=1,  id="heartbeat")
    _scheduler.add_job(_prune_events,            "interval", hours=6,    id="prune_events")
    _scheduler.add_job(_expire_stale_approvals,  "interval", hours=1,    id="expire_approvals")
    _scheduler.start()
    logger.info("Scheduler started")


async def stop_scheduler() -> None:
    _scheduler.shutdown(wait=False)
    logger.info("Scheduler stopped")


def get_scheduler() -> AsyncIOScheduler:
    return _scheduler
