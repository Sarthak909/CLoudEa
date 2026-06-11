import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from services.ollama import generate
from services.event_log import log_event

logger = logging.getLogger(__name__)
router = APIRouter()

_MAX_CONTEXT = 4_000
_MAX_DRAFT   = 8_000


class DraftRequest(BaseModel):
    context: str
    tone: str = "professional"

    @field_validator("context")
    @classmethod
    def context_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("context must not be empty")
        if len(v) > _MAX_CONTEXT:
            raise ValueError(f"context must not exceed {_MAX_CONTEXT} characters")
        return v.strip()


class DraftResponse(BaseModel):
    draft: str
    approved: bool = False


class ApproveRequest(BaseModel):
    draft: str

    @field_validator("draft")
    @classmethod
    def draft_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("draft must not be empty")
        if len(v) > _MAX_DRAFT:
            raise ValueError(f"draft must not exceed {_MAX_DRAFT} characters")
        return v.strip()


@router.post("/draft", response_model=DraftResponse)
async def draft_email(req: DraftRequest, db: AsyncSession = Depends(get_db)):
    try:
        system = f"You are an email assistant. Write in a {req.tone} tone. Output only the email body."
        draft = await generate(req.context, system=system)
        await log_event(db, "mail_draft", req.context[:200])
        return DraftResponse(draft=draft)
    except Exception as e:
        logger.error("draft_email failed: %s", e)
        raise HTTPException(status_code=500, detail="Failed to generate email draft.")


@router.post("/approve")
async def approve_and_send(req: ApproveRequest, db: AsyncSession = Depends(get_db)):
    await log_event(db, "mail_approved", req.draft[:200])
    return {"status": "approved", "message": "Ready to send — integrate SMTP here"}
