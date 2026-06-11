import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from services.event_log import log_event
from orchestrator.orchestrator import build_orchestration_plan

logger = logging.getLogger(__name__)
router = APIRouter()


class OrchestrateRequest(BaseModel):
    request: str

    @field_validator("request")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("request must not be empty")
        return v.strip()


@router.post("/plan")
async def orchestrate(req: OrchestrateRequest, db: AsyncSession = Depends(get_db)) -> dict:
    """Convert a user request into a strict JSON multi-agent execution plan."""
    try:
        plan = await build_orchestration_plan(req.request)
    except ValueError as e:
        logger.error("Orchestrator returned invalid JSON: %s", e)
        raise HTTPException(status_code=502, detail="Orchestrator did not return a valid plan.")
    except Exception as e:
        logger.error("Orchestrator error: %s", e)
        raise HTTPException(status_code=502, detail="Could not reach the planning model.")

    await log_event(db, "orchestration_plan", req.request[:200])
    return plan
