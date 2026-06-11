import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator
import httpx

from services.ollama import chat as ollama_chat

logger = logging.getLogger(__name__)
router = APIRouter()

_MAX_MESSAGE_LEN = 4_096
_MAX_HISTORY_TURNS = 20

_history: list[dict] = []


class HistoryMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[HistoryMessage] | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("message must not be empty")
        if len(stripped) > _MAX_MESSAGE_LEN:
            raise ValueError(
                f"message must not exceed {_MAX_MESSAGE_LEN} characters "
                f"(received {len(stripped)})"
            )
        return stripped


class ChatResponse(BaseModel):
    response: str


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(body: ChatRequest) -> ChatResponse:
    global _history

    if body.history is not None:
        _history = [{"role": m.role, "content": m.content} for m in body.history]

    _history.append({"role": "user", "content": body.message})

    max_msgs = _MAX_HISTORY_TURNS * 2
    if len(_history) > max_msgs:
        _history = _history[-max_msgs:]

    try:
        reply = await ollama_chat(_history)
        _history.append({"role": "assistant", "content": reply})
        return ChatResponse(response=reply)
    except httpx.TimeoutException:
        logger.warning("Ollama /api/chat timed out")
        _history.pop()
        raise HTTPException(
            status_code=504,
            detail="The AI model took too long to respond. Please try again.",
        )
    except httpx.HTTPStatusError as e:
        logger.error("Ollama HTTP error: %s", e)
        _history.pop()
        raise HTTPException(
            status_code=502,
            detail="Could not reach the AI model. Make sure Ollama is running.",
        )
    except Exception as e:
        logger.error("Unexpected chat error: %s", e)
        _history.pop()
        raise HTTPException(status_code=500, detail="An unexpected error occurred.")
