"""
services/email_service.py
──────────────────────────
Email workflow orchestration service.

Orchestrates the full email draft workflow:
  1. Start WorkflowRun
  2. Call EmailProvider.draft_email()
  3. Log EVENT: EMAIL_DRAFTED
  4. Create Approval record
  5. Complete WorkflowRun
  6. Return structured result

The service never calls Graph API directly — it routes through the
registered EmailProvider. Swap MockEmailProvider → MicrosoftGraphEmailProvider
in the registry and this service automatically uses the real Graph API.

LangGraph integration point: if an AgentPlanner is registered, the
WorkflowAdapter.execute_workflow() call allows the planner to intercept
and rewrite the plan before execution.
"""

from __future__ import annotations

import logging
from datetime import datetime, UTC
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from core.agent_orchestration import WorkflowAdapter
from core.exceptions import WorkflowError, ProviderNotRegisteredError
from core.registry import ProviderRegistry
from models.workflow import WorkflowRun
from services.approval_service import ApprovalService
from services.event_service import EventService, EventType

logger = logging.getLogger(__name__)


class EmailService:
    """Static service for email workflow orchestration."""

    @staticmethod
    async def create_draft(
        db:      AsyncSession,
        to:      list[str],
        subject: str,
        body:    str,
        tone:    str = "professional",
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Orchestrate the full email draft workflow.

        Args:
            db      — active database session
            to      — recipient email addresses
            subject — email subject line
            body    — email body text (AI-generated or user-provided)
            tone    — tone hint (e.g. "professional", "friendly")
            context — additional context for event payload

        Returns:
            {
                "draft_id":    str,
                "run_id":      int,
                "approval_id": int,
                "status":      "created",
                "provider":    str,
            }

        Raises:
            WorkflowError on failure (run is marked failed in DB)
        """
        # 1. Start WorkflowRun
        run = WorkflowRun(workflow_name="email_draft", status="running")
        db.add(run)
        await db.commit()
        await db.refresh(run)
        logger.info("WorkflowRun started id=%d name=email_draft", run.id)

        try:
            # 2. (Optional) route through agent planner
            await WorkflowAdapter.execute_workflow(
                workflow_name="email_draft",
                goal=f"Draft email to {', '.join(to)} about: {subject}",
                payload={"to": to, "subject": subject, "tone": tone, **(context or {})},
            )

            # 3. Call the registered email provider
            provider = ProviderRegistry.get_email_provider()
            draft = await provider.draft_email(to=to, subject=subject, body=body, tone=tone)

            # 4. Log typed event
            await EventService.log(
                db,
                EventType.EMAIL_DRAFTED,
                payload={
                    "draft_id": draft.draft_id,
                    "to": to,
                    "subject": subject,
                    "tone": tone,
                    "run_id": run.id,
                },
                weight=5,
            )

            # 5. Create approval record (frontend polls this)
            approval = await ApprovalService.create(
                db,
                workflow_type="email_draft",
                payload={
                    "draft_id": draft.draft_id,
                    "to": to,
                    "subject": subject,
                    "body": body,
                    "tone": tone,
                },
            )
            await EventService.log(db, EventType.APPROVAL_REQUESTED, payload={"approval_id": approval.id, "workflow_type": "email_draft"})

            # 6. Complete WorkflowRun
            run.status       = "completed"
            run.completed_at = datetime.now(UTC)
            await db.commit()

            logger.info("email_draft workflow completed run_id=%d draft_id=%s", run.id, draft.draft_id)
            return {
                "draft_id":    draft.draft_id,
                "run_id":      run.id,
                "approval_id": approval.id,
                "status":      "created",
                "provider":    draft.provider,
            }

        except ProviderNotRegisteredError as e:
            await EmailService._fail_run(db, run, str(e))
            raise WorkflowError("email_draft", "Email provider not registered.")

        except Exception as e:
            logger.error("email_draft workflow failed: %s", e, exc_info=True)
            await EmailService._fail_run(db, run, str(e))
            await EventService.log(db, EventType.EMAIL_DRAFT_FAILED, payload={"error": str(e), "run_id": run.id})
            raise WorkflowError("email_draft", str(e))

    @staticmethod
    async def _fail_run(db: AsyncSession, run: WorkflowRun, reason: str) -> None:
        """Mark a WorkflowRun as failed."""
        try:
            run.status        = "failed"
            run.completed_at  = datetime.now(UTC)
            run.error_message = reason[:500]
            await db.commit()
        except Exception:
            logger.warning("Could not update WorkflowRun status to failed")
