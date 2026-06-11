import logging
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from services.ollama import check_ollama
from services.event_log import log_event

logger = logging.getLogger(__name__)
router = APIRouter()

_last_ollama_state: bool | None = None


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    global _last_ollama_state

    ollama_ok = await check_ollama()

    if ollama_ok != _last_ollama_state:
        payload = f"ollama={'online' if ollama_ok else 'offline'}"
        await log_event(db, "health_state_change", payload)
        logger.info("Ollama state changed: %s", payload)
        _last_ollama_state = ollama_ok

    return {"status": "ok", "ollama": ollama_ok}
