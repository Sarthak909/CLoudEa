import httpx
import logging
from config import settings

logger = logging.getLogger(__name__)

# Module-level client — initialized once by init_http_client() and torn down
# by close_http_client(). Both are called from the FastAPI lifespan hook in main.py.
_client: httpx.AsyncClient | None = None

_GENERATE_TIMEOUT = httpx.Timeout(connect=10, read=60, write=10, pool=5)
_CHAT_TIMEOUT     = httpx.Timeout(connect=10, read=90, write=10, pool=5)
_HEALTH_TIMEOUT   = httpx.Timeout(5)

_SYSTEM_PROMPT = (
    "You are Virtual EA, a calm and intelligent personal assistant. "
    "Be concise, helpful, and warm. Avoid unnecessary filler."
)


def _get_client() -> httpx.AsyncClient:
    if _client is None:
        raise RuntimeError("HTTP client not initialized — call init_http_client() first")
    return _client


async def init_http_client() -> None:
    global _client
    _client = httpx.AsyncClient(
        base_url=settings.ollama_base_url,
        timeout=_GENERATE_TIMEOUT,
        limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
    )
    logger.info("httpx AsyncClient initialized")


async def close_http_client() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None
        logger.info("httpx AsyncClient closed")


async def generate(prompt: str, system: str = "") -> str:
    """Stateless single-turn generation via /api/generate (used by mail routes)."""
    payload: dict = {"model": settings.ollama_model, "prompt": prompt, "stream": False}
    if system:
        payload["system"] = system
    client = _get_client()
    resp = await client.post("/api/generate", json=payload, timeout=_GENERATE_TIMEOUT)
    resp.raise_for_status()
    return resp.json()["response"]


async def chat(
    messages: list[dict],
    system: str = _SYSTEM_PROMPT,
) -> str:
    """
    Multi-turn conversation via /api/chat.

    messages must be a list of {"role": "user"|"assistant", "content": str}
    ordered oldest-first. The system prompt is prepended automatically.
    """
    payload = {
        "model": settings.ollama_model,
        "stream": False,
        "messages": [{"role": "system", "content": system}, *messages],
    }
    client = _get_client()
    resp = await client.post("/api/chat", json=payload, timeout=_CHAT_TIMEOUT)
    resp.raise_for_status()
    return resp.json()["message"]["content"]


async def check_ollama() -> bool:
    try:
        client = _get_client()
        r = await client.get("/api/tags", timeout=_HEALTH_TIMEOUT)
        return r.status_code == 200
    except Exception:
        return False
