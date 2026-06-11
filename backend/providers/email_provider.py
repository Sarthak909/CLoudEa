"""
providers/email_provider.py
────────────────────────────
Abstract base class for email providers + mock implementation.

Integration instructions (Microsoft Graph developer):
──────────────────────────────────────────────────────
1. Create: backend/providers/graph_email_provider.py
2. Implement:
       class MicrosoftGraphEmailProvider(EmailProvider):
           async def draft_email(self, ...) -> EmailDraft: ...
           async def send_email(self, ...) -> bool: ...
           async def list_inbox(self, ...) -> list[InboxItem]: ...
3. In main.py lifespan, replace the mock registration:
       from providers.graph_email_provider import MicrosoftGraphEmailProvider
       ProviderRegistry.register_email_provider(
           MicrosoftGraphEmailProvider(token=graph_token)
       )

No other files need to change.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────
# Shared Data Classes
# ─────────────────────────────────────────

@dataclass
class EmailDraft:
    """Represents an email draft returned by the provider."""
    draft_id:   str
    to:         list[str]
    subject:    str
    body:       str
    tone:       str
    created_at: datetime = field(default_factory=datetime.utcnow)
    provider:   str = "unknown"


@dataclass
class InboxItem:
    """Represents a single item from the inbox."""
    message_id: str
    sender:     str
    subject:    str
    snippet:    str
    received_at: datetime
    is_read:    bool = False


# ─────────────────────────────────────────
# Abstract Base Class
# ─────────────────────────────────────────

class EmailProvider(ABC):
    """
    Abstract interface for email operations.

    Implement this class to connect to any email backend
    (Microsoft Graph, SMTP, Gmail API, etc.).
    """

    @abstractmethod
    async def draft_email(
        self,
        to:      list[str],
        subject: str,
        body:    str,
        tone:    str = "professional",
    ) -> EmailDraft:
        """
        Create an email draft (does NOT send).

        Args:
            to      — list of recipient email addresses
            subject — email subject line
            body    — plain-text or HTML email body
            tone    — writing tone hint (for AI generation context)

        Returns:
            EmailDraft with a provider-assigned draft_id
        """
        raise NotImplementedError

    @abstractmethod
    async def send_email(self, draft_id: str) -> bool:
        """
        Send a previously created draft.

        Args:
            draft_id — the draft_id returned by draft_email()

        Returns:
            True if sent successfully, False otherwise
        """
        raise NotImplementedError

    @abstractmethod
    async def list_inbox(
        self,
        limit: int = 20,
        unread_only: bool = False,
    ) -> list[InboxItem]:
        """
        Fetch recent inbox items.

        Args:
            limit       — max number of items to return
            unread_only — if True, return only unread messages

        Returns:
            list of InboxItem
        """
        raise NotImplementedError

    @abstractmethod
    async def health_check(self) -> bool:
        """
        Verify the provider is reachable and authenticated.

        Returns:
            True if healthy
        """
        raise NotImplementedError


# ─────────────────────────────────────────
# Mock Implementation
# ─────────────────────────────────────────

class MockEmailProvider(EmailProvider):
    """
    Mock email provider for development and testing.

    Returns realistic fake data. No external calls.
    Swap this for MicrosoftGraphEmailProvider when the Graph developer
    delivers their implementation.
    """

    async def draft_email(
        self,
        to:      list[str],
        subject: str,
        body:    str,
        tone:    str = "professional",
    ) -> EmailDraft:
        import uuid
        draft_id = f"mock_draft_{uuid.uuid4().hex[:8]}"
        logger.info("[MockEmailProvider] draft_email to=%s subject=%r id=%s", to, subject, draft_id)
        return EmailDraft(
            draft_id=draft_id,
            to=to,
            subject=subject,
            body=body,
            tone=tone,
            provider="MockEmailProvider",
        )

    async def send_email(self, draft_id: str) -> bool:
        logger.info("[MockEmailProvider] send_email draft_id=%s (mock — not actually sent)", draft_id)
        return True

    async def list_inbox(
        self,
        limit: int = 20,
        unread_only: bool = False,
    ) -> list[InboxItem]:
        logger.info("[MockEmailProvider] list_inbox limit=%d unread_only=%s", limit, unread_only)
        return [
            InboxItem(
                message_id="mock_msg_001",
                sender="alice@example.com",
                subject="Project sync tomorrow?",
                snippet="Hey, are you free tomorrow at 3pm for a quick sync...",
                received_at=datetime.utcnow(),
                is_read=False,
            ),
            InboxItem(
                message_id="mock_msg_002",
                sender="bob@example.com",
                subject="Re: Q3 Report",
                snippet="Thanks for sending over the report. A few comments...",
                received_at=datetime.utcnow(),
                is_read=True,
            ),
        ][:limit]

    async def health_check(self) -> bool:
        return True
