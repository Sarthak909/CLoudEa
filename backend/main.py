import logging
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import init_db
# ── Week 1 imports (unchanged) ────────────────────────────────────────────────
from routers import health, mail, tasks, chat
from services.scheduler import start_scheduler, stop_scheduler
from services.ollama import init_http_client, close_http_client
# ── Week 2 imports ────────────────────────────────────────────────────────────
from api import email, calendar, approval, events, health as health_full, contacts
from middleware.error_handler import register_error_handlers
from core.registry import ProviderRegistry
# Models must be imported so SQLAlchemy discovers them for create_all
from models import event, contact, meeting, approval as approval_model, workflow  # noqa: F401

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s"
)
logger = logging.getLogger(__name__)


def _register_providers() -> None:
    """
    Bootstrap provider registry with mock implementations.

    ── Microsoft Graph developer ─────────────────────────────────────────────
    Replace these registrations with real providers:

        from providers.graph_email_provider import MicrosoftGraphEmailProvider
        from providers.graph_calendar_provider import MicrosoftGraphCalendarProvider
        ProviderRegistry.register_email_provider(MicrosoftGraphEmailProvider(token=...))
        ProviderRegistry.register_calendar_provider(MicrosoftGraphCalendarProvider(token=...))

    ── LangGraph developer ───────────────────────────────────────────────────
    Register your planner and executor after implementing them:

        from agents.langgraph_planner import LangGraphPlanner, LangGraphToolExecutor
        ProviderRegistry.register_agent_planner(LangGraphPlanner())
        ProviderRegistry.register_tool_executor(LangGraphToolExecutor())
    """
    from providers.email_provider import MockEmailProvider
    from providers.calendar_provider import MockCalendarProvider

    ProviderRegistry.register_email_provider(MockEmailProvider())
    ProviderRegistry.register_calendar_provider(MockCalendarProvider())
    logger.info("Providers registered: %s", ProviderRegistry.status())


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up Virtual EA backend (Week 2)...")
    await init_db()
    await init_http_client()
    await start_scheduler()
    _register_providers()
    yield
    logger.info("Shutting down...")
    await stop_scheduler()
    await close_http_client()


app = FastAPI(
    title=settings.app_name,
    description="Virtual EA — AI-powered administrative assistant backend",
    version="2.0.0",
    lifespan=lifespan,
)

# ── Middleware ─────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
register_error_handlers(app)

# ── Week 1 routers (unchanged, preserved) ─────────────────────────────────────
app.include_router(health.router)
app.include_router(chat.router)
app.include_router(mail.router,  prefix="/mail")
app.include_router(tasks.router, prefix="/tasks")

# ── Week 2 routers ────────────────────────────────────────────────────────────
app.include_router(email.router)
app.include_router(calendar.router)
app.include_router(approval.router)
app.include_router(contacts.router)
app.include_router(events.router)
app.include_router(health_full.router)

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_config=None,
    )
