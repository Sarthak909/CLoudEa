"""
schemas/workflow.py
────────────────────
Pydantic v2 schemas for WorkflowRun.
"""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class WorkflowRunOut(BaseModel):
    id:            int
    workflow_name: str
    status:        str
    error_message: str | None
    started_at:    datetime
    completed_at:  datetime | None

    model_config = {"from_attributes": True}
