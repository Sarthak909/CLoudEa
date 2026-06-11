"""
core/registry.py
────────────────
ProviderRegistry — lightweight dependency injection container.

Holds singleton instances of:
  • EmailProvider      — swapped to MicrosoftGraphEmailProvider when Graph dev is ready
  • CalendarProvider   — swapped to MicrosoftGraphCalendarProvider when Graph dev is ready
  • AgentPlanner       — swapped to LangGraphPlanner when agent dev is ready
  • ToolExecutor       — swapped to LangGraphToolExecutor when agent dev is ready

Usage (bootstrap in main.py lifespan):
    from providers.email_provider import MockEmailProvider
    ProviderRegistry.register_email_provider(MockEmailProvider())

Usage (service layer):
    provider = ProviderRegistry.get_email_provider()

Integration points:
  ─ Microsoft Graph dev: register MicrosoftGraphEmailProvider here
  ─ LangGraph dev: register LangGraphPlanner here
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from providers.email_provider import EmailProvider
    from providers.calendar_provider import CalendarProvider
    from core.agent_orchestration import AgentPlanner, ToolExecutor

logger = logging.getLogger(__name__)


class ProviderRegistry:
    """
    Module-level singleton registry.
    All attributes are class-level — no instantiation required.
    """

    _email_provider: "EmailProvider | None" = None
    _calendar_provider: "CalendarProvider | None" = None
    _agent_planner: "AgentPlanner | None" = None
    _tool_executor: "ToolExecutor | None" = None

    # ── Registration ──────────────────────────────────────────────────────────

    @classmethod
    def register_email_provider(cls, provider: "EmailProvider") -> None:
        cls._email_provider = provider
        logger.info("EmailProvider registered: %s", type(provider).__name__)

    @classmethod
    def register_calendar_provider(cls, provider: "CalendarProvider") -> None:
        cls._calendar_provider = provider
        logger.info("CalendarProvider registered: %s", type(provider).__name__)

    @classmethod
    def register_agent_planner(cls, planner: "AgentPlanner") -> None:
        cls._agent_planner = planner
        logger.info("AgentPlanner registered: %s", type(planner).__name__)

    @classmethod
    def register_tool_executor(cls, executor: "ToolExecutor") -> None:
        cls._tool_executor = executor
        logger.info("ToolExecutor registered: %s", type(executor).__name__)

    # ── Retrieval ─────────────────────────────────────────────────────────────

    @classmethod
    def get_email_provider(cls) -> "EmailProvider":
        from core.exceptions import ProviderNotRegisteredError
        if cls._email_provider is None:
            raise ProviderNotRegisteredError("EmailProvider")
        return cls._email_provider

    @classmethod
    def get_calendar_provider(cls) -> "CalendarProvider":
        from core.exceptions import ProviderNotRegisteredError
        if cls._calendar_provider is None:
            raise ProviderNotRegisteredError("CalendarProvider")
        return cls._calendar_provider

    @classmethod
    def get_agent_planner(cls) -> "AgentPlanner":
        from core.exceptions import ProviderNotRegisteredError
        if cls._agent_planner is None:
            raise ProviderNotRegisteredError("AgentPlanner")
        return cls._agent_planner

    @classmethod
    def get_tool_executor(cls) -> "ToolExecutor":
        from core.exceptions import ProviderNotRegisteredError
        if cls._tool_executor is None:
            raise ProviderNotRegisteredError("ToolExecutor")
        return cls._tool_executor

    # ── Introspection (used by health service) ───────────────────────────────

    @classmethod
    def status(cls) -> dict[str, str | None]:
        return {
            "email_provider": type(cls._email_provider).__name__ if cls._email_provider else None,
            "calendar_provider": type(cls._calendar_provider).__name__ if cls._calendar_provider else None,
            "agent_planner": type(cls._agent_planner).__name__ if cls._agent_planner else None,
            "tool_executor": type(cls._tool_executor).__name__ if cls._tool_executor else None,
        }
