import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from services.event_log import log_event
from planner.email_planner import build_email_plan

logger = logging.getLogger(__name__)
router = APIRouter()


class PlanRequest(BaseModel):
    input: str

    @field_validator("input")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("input must not be empty")
        return v.strip()


@router.post("/plan")
async def plan_email(req: PlanRequest, db: AsyncSession = Depends(get_db)) -> dict:
    """Convert an email request or incoming-email event into a strict JSON plan."""
    try:
        plan = await build_email_plan(req.input)
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="The AI model took too long to respond.")
    except httpx.HTTPStatusError:
        raise HTTPException(status_code=502, detail="Could not reach the AI model. Make sure Ollama is running.")
    except ValueError as e:
        logger.error("Email planner returned invalid JSON: %s", e)
        raise HTTPException(status_code=502, detail="Planner did not return valid JSON.")

    await log_event(db, "email_plan", req.input[:200])
    return plan
