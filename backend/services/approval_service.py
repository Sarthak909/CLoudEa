"""
services/approval_service.py
─────────────────────────────
Approval workflow state machine.

State transitions:
    PENDING → APPROVED   (via decide())
    PENDING → REJECTED   (via decide())
    PENDING → EXPIRED    (via expire_stale() — called by scheduler job)

All transition violations raise ApprovalError.

Usage (from API routers):
    approval = await ApprovalService.create(db, workflow_type="email_draft", payload={...})
    approval = await ApprovalService.decide(db, approval_id=1, decision="approved")
    approval = await ApprovalService.get(db, approval_id=1)
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, UTC
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.approval import Approval
from core.exceptions import NotFoundError, ApprovalError

logger = logging.getLogger(__name__)

# Approvals pending longer than this are auto-expired by the scheduler
_EXPIRY_HOURS = 24


class ApprovalService:
    """Static service class for approval workflow operations."""

    @staticmethod
    async def create(
        db:            AsyncSession,
        workflow_type: str,
        payload:       dict[str, Any] | None = None,
    ) -> Approval:
        """
        Create a new approval record in PENDING state.

        Args:
            db            — active database session
            workflow_type — e.g. "email_draft", "calendar_schedule"
            payload       — arbitrary context dict (stored as JSON)

        Returns:
            Persisted Approval record
        """
        approval = Approval(
            workflow_type=workflow_type,
            status="pending",
            payload=json.dumps(payload) if payload else None,
        )
        db.add(approval)
        await db.commit()
        await db.refresh(approval)
        logger.info("Approval created id=%d type=%s", approval.id, workflow_type)
        return approval

    @staticmethod
    async def get(db: AsyncSession, approval_id: int) -> Approval:
        """
        Fetch an approval record by ID.

        Raises:
            NotFoundError if the record doesn't exist
        """
        result = await db.execute(
            select(Approval).where(Approval.id == approval_id)
        )
        approval = result.scalar_one_or_none()
        if approval is None:
            raise NotFoundError("Approval", approval_id)
        return approval

    @staticmethod
    async def decide(
        db:          AsyncSession,
        approval_id: int,
        decision:    str,   # "approved" | "rejected"
    ) -> Approval:
        """
        Apply a decision to a PENDING approval.

        Args:
            db          — active database session
            approval_id — the approval to update
            decision    — "approved" or "rejected"

        Returns:
            Updated Approval record

        Raises:
            NotFoundError   — approval not found
            ApprovalError   — approval is not in PENDING state
            ApprovalError   — invalid decision value
        """
        if decision not in ("approved", "rejected"):
            raise ApprovalError(f"Invalid decision '{decision}'. Must be 'approved' or 'rejected'.")

        approval = await ApprovalService.get(db, approval_id)

        if approval.status != "pending":
            raise ApprovalError(
                f"Approval {approval_id} is in '{approval.status}' state "
                f"and cannot be updated. Only 'pending' approvals can be decided."
            )

        approval.status      = decision
        approval.approved_at = datetime.now(UTC)
        await db.commit()
        await db.refresh(approval)

        logger.info("Approval id=%d → %s", approval_id, decision)
        return approval

    @staticmethod
    async def list_pending(db: AsyncSession) -> list[Approval]:
        """Return all PENDING approvals, oldest first."""
        result = await db.execute(
            select(Approval)
            .where(Approval.status == "pending")
            .order_by(Approval.created_at.asc())
        )
        return list(result.scalars())

    @staticmethod
    async def expire_stale(db: AsyncSession) -> int:
        """
        Mark PENDING approvals older than _EXPIRY_HOURS as EXPIRED.
        Called by the APScheduler job in scheduler.py.

        Returns:
            Number of records expired
        """
        cutoff = datetime.now(UTC) - timedelta(hours=_EXPIRY_HOURS)
        result = await db.execute(
            update(Approval)
            .where(Approval.status == "pending")
            .where(Approval.created_at < cutoff)
            .values(status="expired", approved_at=datetime.now(UTC))
            .returning(Approval.id)
        )
        expired_ids = result.scalars().all()
        await db.commit()
        count = len(list(expired_ids))
        if count:
            logger.info("Expired %d stale approvals (older than %dh)", count, _EXPIRY_HOURS)
        return count
