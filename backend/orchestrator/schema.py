"""Pydantic schema and validation for the Orchestration Layer plan."""

from typing import Any, Literal

from pydantic import BaseModel, Field

# --- Enum type aliases -------------------------------------------------------

AgentName = Literal[
    "email", "calendar", "team", "briefing", "confidential", "rag", "queue", "admin", "none"
]

RequestType = Literal[
    "direct_answer",
    "agent_task",
    "multi_agent_task",
    "automation_task",
    "scheduled_task",
    "background_task",
    "clarification_needed",
    "unsupported",
]

Level = Literal["low", "medium", "high", "critical"]

ApprovalAction = Literal[
    "send_email",
    "reply_email",
    "forward_email",
    "schedule_meeting",
    "reschedule_meeting",
    "cancel_meeting",
    "delete_email",
    "reveal_confidential_data",
    "store_confidential_memory",
    "share_file",
    "external_commitment",
    "none",
]

ExecutionMode = Literal[
    "immediate",
    "approval_required",
    "background_queue",
    "scheduled",
    "clarification_required",
    "blocked",
]


# --- Nested models -----------------------------------------------------------

class ContextRequirements(BaseModel):
    needs_email_context: bool = False
    needs_calendar_context: bool = False
    needs_team_context: bool = False
    needs_confidential_context: bool = False
    needs_rag_memory: bool = False
    needs_user_confirmation: bool = False


class AgentStep(BaseModel):
    step: int = 1
    agent: AgentName
    task: str = ""
    reason: str = ""
    input_payload: dict[str, Any] = Field(default_factory=dict)
    expected_output: str = ""
    can_execute_now: bool = True


class ApprovalGate(BaseModel):
    required: bool = False
    approval_action: ApprovalAction = "none"
    reason: str = ""
    question_to_user: str | None = None
    options: list[str] = Field(default_factory=list)


class QueuePlan(BaseModel):
    required: bool = False
    queue_type: str | None = None
    schedule: str | None = None
    job_payload: dict[str, Any] = Field(default_factory=dict)
    reason: str = ""


class RagPlan(BaseModel):
    required: bool = False
    query: str | None = None
    memory_scope: str = "general"
    filters: dict[str, Any] = Field(default_factory=dict)
    reason: str = ""


class Safety(BaseModel):
    blocked: bool = False
    blocked_reason: str | None = None
    sensitive_data_involved: bool = False
    external_action: bool = False
    irreversible_action: bool = False


class FinalResponseToUser(BaseModel):
    # type is not enumerated in the spec; keep permissive but defaulted.
    type: str = "answer"
    message: str = ""


class OrchestrationPlan(BaseModel):
    orchestrator: Literal["virtual_admin"] = "virtual_admin"
    plan_version: str = "1.0"
    user_request: str = ""
    request_type: RequestType = "direct_answer"
    intent: str = ""
    confidence: float = 0.0
    selected_agents: list[AgentName] = Field(default_factory=list)
    requires_rag: bool = False
    requires_queue: bool = False
    requires_approval: bool = False
    priority: Level = "low"
    risk_level: Level = "low"
    execution_mode: ExecutionMode = "immediate"
    missing_information: list[str] = Field(default_factory=list)
    context_requirements: ContextRequirements = Field(default_factory=ContextRequirements)
    agent_sequence: list[AgentStep] = Field(default_factory=list)
    approval_gate: ApprovalGate = Field(default_factory=ApprovalGate)
    queue_plan: QueuePlan = Field(default_factory=QueuePlan)
    rag_plan: RagPlan = Field(default_factory=RagPlan)
    safety: Safety = Field(default_factory=Safety)
    final_response_to_user: FinalResponseToUser = Field(default_factory=FinalResponseToUser)


def empty_plan() -> dict:
    """Return a fresh strict schema dict with safe default values."""
    return OrchestrationPlan().model_dump()


def validate_orchestration_plan(plan: dict) -> dict:
    """Validate a plan dict against OrchestrationPlan and return a clean dict.

    Raises pydantic.ValidationError on invalid enum values (agents, request_type,
    priority, risk_level, approval_action, execution_mode).
    """
    return OrchestrationPlan.model_validate(plan).model_dump()
