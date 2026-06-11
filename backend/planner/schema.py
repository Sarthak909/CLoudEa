"""Pydantic schema and validation for the Email Agent plan."""

from typing import Any, Literal

from pydantic import BaseModel, Field

# --- Enum type aliases -------------------------------------------------------

RequestType = Literal[
    "incoming_email_event",
    "user_email_query",
    "send_email",
    "reply_email",
    "search_email",
    "summarize_email",
    "draft_email",
    "multi_agent_email_task",
]

Provider = Literal["graph_api", "gmail_api", "unknown"]

Category = Literal[
    "informational",
    "urgent_issue",
    "meeting_request",
    "follow_up_or_reminder",
    "internal_team_update",
    "report_or_data",
    "finance_or_approval",
    "hr_or_hiring",
    "client_or_external",
    "spam_or_low_priority",
    "unknown",
    "ambiguous",
]

Level = Literal["low", "medium", "high", "critical"]

TriggerAgentName = Literal["calendar", "briefing", "team", "admin"]

ToolName = Literal[
    "graph_api",
    "gmail_api",
    "rag",
    "calendar_agent",
    "briefing_agent",
    "team_agent",
    "admin_agent",
    "user_confirmation",
    "none",
]

FinalResponseType = Literal[
    "answer",
    "notification",
    "approval_request",
    "clarification",
    "summary",
    "draft_ready",
]

MemoryType = Literal[
    "email_summary",
    "decision",
    "task",
    "meeting_context",
    "project_update",
    "team_update",
    "client_context",
    "report",
    "none",
]

Sensitivity = Literal["public", "internal", "confidential", "restricted"]

RetentionPolicy = Literal["short_term", "long_term", "do_not_store"]


# --- Nested models -----------------------------------------------------------

class EmailContext(BaseModel):
    email_id: str | None = None
    thread_id: str | None = None
    sender: str | None = None
    recipients: list[str] = Field(default_factory=list)
    subject: str | None = None
    received_at: str | None = None
    body_summary: str | None = None
    attachments: list[Any] = Field(default_factory=list)
    detected_people: list[str] = Field(default_factory=list)
    detected_dates: list[str] = Field(default_factory=list)
    detected_deadlines: list[str] = Field(default_factory=list)
    detected_projects: list[str] = Field(default_factory=list)


class Classification(BaseModel):
    category: Category = "unknown"
    urgency: Level = "low"
    importance: Level = "low"
    requires_ceo_attention: bool = False
    requires_action: bool = False
    requires_approval: bool = False
    is_confidential: bool = False
    is_calendar_related: bool = False
    is_team_related: bool = False
    is_briefing_related: bool = False
    is_finance_or_approval_related: bool = False
    is_ambiguous: bool = False


class RagMemory(BaseModel):
    should_store: bool = False
    memory_type: MemoryType = "none"
    sensitivity: Sensitivity = "internal"
    retention_policy: RetentionPolicy = "do_not_store"
    summary_to_store: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class TriggerAgent(BaseModel):
    agent: TriggerAgentName
    reason: str = ""
    priority: Level = "low"
    payload: dict[str, Any] = Field(default_factory=dict)


class CeoNotification(BaseModel):
    should_notify: bool = False
    reason: str = ""
    message: str | None = None
    notification_priority: Level = "low"


class ApprovalGate(BaseModel):
    required: bool = False
    reason: str = ""
    approval_question: str | None = None
    options: list[str] = Field(default_factory=list)


class Action(BaseModel):
    step: int = 1
    tool: ToolName = "none"
    operation: str = ""
    parameters: dict[str, Any] = Field(default_factory=dict)
    requires_approval_before_execution: bool = False
    expected_output: str = ""


class FinalResponseToUser(BaseModel):
    type: FinalResponseType = "answer"
    message: str = ""


class Safety(BaseModel):
    can_execute_now: bool = False
    blocked_reason: str | None = None
    risk_level: Level = "low"


class EmailPlan(BaseModel):
    agent: Literal["email"] = "email"
    plan_version: str = "1.0"
    request_type: RequestType = "user_email_query"
    intent: str = ""
    confidence: float = 0.0
    provider: Provider = "unknown"
    email_context: EmailContext = Field(default_factory=EmailContext)
    classification: Classification = Field(default_factory=Classification)
    rag_memory: RagMemory = Field(default_factory=RagMemory)
    trigger_agents: list[TriggerAgent] = Field(default_factory=list)
    ceo_notification: CeoNotification = Field(default_factory=CeoNotification)
    approval_gate: ApprovalGate = Field(default_factory=ApprovalGate)
    missing_information: list[str] = Field(default_factory=list)
    actions: list[Action] = Field(default_factory=list)
    final_response_to_user: FinalResponseToUser = Field(default_factory=FinalResponseToUser)
    safety: Safety = Field(default_factory=Safety)


def empty_plan() -> dict:
    """Return a fresh strict schema dict with safe default values."""
    return EmailPlan().model_dump()


def validate_email_plan(plan: dict) -> dict:
    """Validate a plan dict against the EmailPlan schema and return a clean dict.

    Raises pydantic.ValidationError on invalid enum values, tool names, or
    trigger agent names.
    """
    return EmailPlan.model_validate(plan).model_dump()
