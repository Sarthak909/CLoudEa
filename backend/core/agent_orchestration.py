"""
core/agent_orchestration.py
────────────────────────────
Abstract interfaces for the agent orchestration layer.

These are the seams for the LangGraph developer.

Integration instructions (LangGraph developer):
─────────────────────────────────────────────────
1. Create a new file: backend/agents/langgraph_planner.py
2. Subclass AgentPlanner and ToolExecutor
3. Implement all abstract methods
4. In main.py lifespan, register:
       from agents.langgraph_planner import LangGraphPlanner, LangGraphToolExecutor
       ProviderRegistry.register_agent_planner(LangGraphPlanner())
       ProviderRegistry.register_tool_executor(LangGraphToolExecutor())

The WorkflowAdapter is the bridge between FastAPI services and the agent layer.
EmailService and CalendarService call WorkflowAdapter.execute_workflow() — when
an agent planner is registered, it handles the plan; otherwise falls back to
direct service execution.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


# ─────────────────────────────────────────
# Plan & Step DTOs (shared data contracts)
# ─────────────────────────────────────────

class WorkflowStep:
    """
    A single step in an agent-generated plan.

    Attributes:
        tool_name   — identifier of the tool to call (e.g. "draft_email", "schedule_meeting")
        parameters  — dict of parameters to pass to the tool
        depends_on  — optional list of step indices this step depends on
    """

    def __init__(
        self,
        tool_name: str,
        parameters: dict[str, Any],
        depends_on: list[int] | None = None,
    ) -> None:
        self.tool_name = tool_name
        self.parameters = parameters
        self.depends_on = depends_on or []

    def __repr__(self) -> str:
        return f"WorkflowStep(tool={self.tool_name!r}, params={self.parameters})"


class WorkflowPlan:
    """
    An ordered list of WorkflowStep objects produced by AgentPlanner.

    Attributes:
        goal    — natural-language description of the goal
        steps   — ordered list of steps (may be parallel via depends_on)
        context — arbitrary metadata the planner attaches
    """

    def __init__(
        self,
        goal: str,
        steps: list[WorkflowStep],
        context: dict[str, Any] | None = None,
    ) -> None:
        self.goal = goal
        self.steps = steps
        self.context = context or {}

    def __repr__(self) -> str:
        return f"WorkflowPlan(goal={self.goal!r}, steps={len(self.steps)})"


# ─────────────────────────────────────────
# Abstract Interfaces
# ─────────────────────────────────────────

class AgentPlanner(ABC):
    """
    Produces a WorkflowPlan from a natural-language goal and context.

    LangGraph developer: implement create_plan() with your graph-based planner.
    """

    @abstractmethod
    async def create_plan(
        self,
        goal: str,
        context: dict[str, Any] | None = None,
    ) -> WorkflowPlan:
        """
        Given a goal string and optional context, return a WorkflowPlan.

        Args:
            goal    — e.g. "Draft a polite follow-up email to John and schedule a 30-min call"
            context — optional metadata (e.g. contact info, calendar state)

        Returns:
            WorkflowPlan with ordered steps
        """
        raise NotImplementedError

    @abstractmethod
    async def refine_plan(
        self,
        plan: WorkflowPlan,
        feedback: str,
    ) -> WorkflowPlan:
        """
        Given an existing plan and user feedback, return a revised plan.

        Args:
            plan     — original WorkflowPlan
            feedback — user's correction or refinement instruction

        Returns:
            Revised WorkflowPlan
        """
        raise NotImplementedError


class ToolExecutor(ABC):
    """
    Executes a single WorkflowStep and returns its result.

    LangGraph developer: implement execute() to dispatch to actual tools.
    """

    @abstractmethod
    async def execute(
        self,
        step: WorkflowStep,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Execute a single workflow step.

        Args:
            step    — the WorkflowStep to execute
            context — shared context across the plan execution

        Returns:
            dict with at minimum {"status": "ok"|"error", "result": Any}
        """
        raise NotImplementedError

    @abstractmethod
    async def get_available_tools(self) -> list[dict[str, Any]]:
        """
        Return a list of tool descriptors the executor supports.

        Each descriptor should have:
            {"name": str, "description": str, "parameters": dict}

        Used by AgentPlanner to know what tools are available.
        """
        raise NotImplementedError


# ─────────────────────────────────────────
# WorkflowAdapter — service ↔ agent bridge
# ─────────────────────────────────────────

class WorkflowAdapter:
    """
    Bridge between FastAPI service layer and agent orchestration.

    EmailService and CalendarService call execute_workflow().
    If an AgentPlanner is registered, it handles plan creation.
    If not, falls back to direct (mock) execution.

    This means the system works without a LangGraph implementation —
    and seamlessly upgrades when one is registered.
    """

    @staticmethod
    async def execute_workflow(
        workflow_name: str,
        goal: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Execute a named workflow, routing through agent planner if available.

        Args:
            workflow_name — e.g. "email_draft", "calendar_schedule"
            goal          — natural-language description
            payload       — structured input data

        Returns:
            {"status": "ok"|"fallback", "result": Any}
        """
        from core.registry import ProviderRegistry
        from core.exceptions import ProviderNotRegisteredError

        try:
            planner = ProviderRegistry.get_agent_planner()
            executor = ProviderRegistry.get_tool_executor()

            plan = await planner.create_plan(goal=goal, context=payload)
            results: list[dict[str, Any]] = []
            for step in plan.steps:
                result = await executor.execute(step, context=payload)
                results.append(result)

            return {"status": "ok", "workflow": workflow_name, "results": results}

        except ProviderNotRegisteredError:
            # No agent planner registered yet — return a passthrough result
            # so services can continue with direct execution
            return {"status": "fallback", "workflow": workflow_name, "payload": payload}
