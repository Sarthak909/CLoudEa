"""
services/calendar_service.py
─────────────────────────────
Calendar workflow orchestration service.

Orchestrates:
  - schedule_meeting: create meeting record + provider event + approval
  - check_conflicts:  delegate to provider, return conflict + suggestion data

Same pattern as EmailService — routes through ProviderRegistry,
tracks WorkflowRun, logs typed events, creates Approval for scheduling.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, UTC
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from core.agent_orchestration import WorkflowAdapter
from core.exceptions import WorkflowError, ProviderNotRegisteredError
from core.registry import ProviderRegistry
from models.meeting import Meeting
from models.workflow import WorkflowRun
from services.approval_service import ApprovalService
from services.event_service import EventService, EventType

logger = logging.getLogger(__name__)


class CalendarService:
    """Static service for calendar workflow orchestration."""

    @staticmethod
    async def schedule_meeting(
        db:           AsyncSession,
        title:        str,
        start_time:   datetime | None,
        end_time:     datetime | None,
        attendees:    list[str],
        duration_min: int = 30,
    ) -> dict[str, Any]:
        """
        Orchestrate the full meeting scheduling workflow.

        Args:
            db           — active database session
            title        — meeting title
            start_time   — desired start (or None to use mock slot)
            end_time     — desired end   (or None to derive from duration)
            attendees    — list of attendee email addresses
            duration_min — duration in minutes (used when start/end not provided)

        Returns:
            {
                "meeting_id":  int,
                "run_id":      int,
                "approval_id": int,
                "status":      "scheduled",
                "mock_slot":   {...} | None,
            }
        """
        # 1. WorkflowRun
        run = WorkflowRun(workflow_name="calendar_schedule", status="running")
        db.add(run)
        await db.commit()
        await db.refresh(run)

        try:
            # 2. Agent planner hook
            await WorkflowAdapter.execute_workflow(
                workflow_name="calendar_schedule",
                goal=f"Schedule '{title}' with {', '.join(attendees)}",
                payload={"title": title, "attendees": attendees, "duration_min": duration_min},
            )

            # 3. Resolve times via provider if not supplied
            provider = ProviderRegistry.get_calendar_provider()
            mock_slot_data: dict | None = None

            if start_time is None or end_time is None:
                slots = await provider.find_free_slots(duration_min=duration_min, attendees=attendees)
                if slots:
                    start_time = slots[0].start
                    end_time   = slots[0].end
                    mock_slot_data = {
                        "label": slots[0].label,
                        "start": start_time.isoformat(),
                        "end":   end_time.isoformat(),
                    }
                else:
                    # Absolute fallback — tomorrow 10am UTC
                    start_time = datetime.now(UTC).replace(hour=10, minute=0, second=0, microsecond=0) + timedelta(days=1)
                    end_time   = start_time + timedelta(minutes=duration_min)

            # 4. Create Meeting record
            meeting = Meeting(
                title=title,
                start_time=start_time,
                end_time=end_time,
                status="proposed",
            )
            db.add(meeting)
            await db.commit()
            await db.refresh(meeting)

            # 5. Call provider to create event
            calendar_event = await provider.schedule_meeting(
                title=title, start=start_time, end=end_time, attendees=attendees
            )
            meeting.external_id = calendar_event.event_id
            await db.commit()

            # 6. Log typed event
            await EventService.log(
                db,
                EventType.MEETING_CREATED,
                payload={
                    "meeting_id": meeting.id,
                    "title": title,
                    "start_time": start_time.isoformat(),
                    "attendees": attendees,
                    "run_id": run.id,
                },
                weight=4,
            )

            # 7. Create approval (meeting requires user confirmation)
            approval = await ApprovalService.create(
                db,
                workflow_type="calendar_schedule",
                payload={
                    "meeting_id": meeting.id,
                    "title": title,
                    "start_time": start_time.isoformat(),
                    "end_time": end_time.isoformat(),
                    "attendees": attendees,
                },
            )
            await EventService.log(db, EventType.APPROVAL_REQUESTED, payload={"approval_id": approval.id, "workflow_type": "calendar_schedule"})

            # 8. Complete WorkflowRun
            run.status = "completed"
            run.completed_at = datetime.now(UTC)
            await db.commit()

            return {
                "meeting_id":  meeting.id,
                "run_id":      run.id,
                "approval_id": approval.id,
                "status":      "scheduled",
                "mock_slot":   mock_slot_data,
            }

        except ProviderNotRegisteredError as e:
            await CalendarService._fail_run(db, run, str(e))
            raise WorkflowError("calendar_schedule", "Calendar provider not registered.")

        except Exception as e:
            logger.error("calendar_schedule workflow failed: %s", e, exc_info=True)
            await CalendarService._fail_run(db, run, str(e))
            raise WorkflowError("calendar_schedule", str(e))

    @staticmethod
    async def check_conflicts(
        db:        AsyncSession,
        start:     datetime,
        end:       datetime,
        attendees: list[str],
    ) -> dict[str, Any]:
        """
        Check calendar conflicts and return free slot suggestions.

        Returns:
            {
                "has_conflicts":    bool,
                "conflicts":        [...],
                "suggested_slots":  [...],
            }
        """
        try:
            provider   = ProviderRegistry.get_calendar_provider()
            conflicts  = await provider.check_conflicts(start=start, end=end, attendees=attendees)
            duration   = int((end - start).total_seconds() / 60) or 30
            free_slots = await provider.find_free_slots(duration_min=duration, attendees=attendees)

            return {
                "has_conflicts": len(conflicts) > 0,
                "conflicts": [
                    {
                        "event_id": c.event_id,
                        "title":    c.title,
                        "start":    c.start.isoformat(),
                        "end":      c.end.isoformat(),
                    }
                    for c in conflicts
                ],
                "suggested_slots": [
                    {"label": s.label, "start": s.start.isoformat(), "end": s.end.isoformat()}
                    for s in free_slots
                ],
            }
        except ProviderNotRegisteredError:
            raise WorkflowError("check_conflicts", "Calendar provider not registered.")

    @staticmethod
    async def _fail_run(db: AsyncSession, run: WorkflowRun, reason: str) -> None:
        try:
            run.status        = "failed"
            run.completed_at  = datetime.now(UTC)
            run.error_message = reason[:500]
            await db.commit()
        except Exception:
            logger.warning("Could not update WorkflowRun status to failed")
