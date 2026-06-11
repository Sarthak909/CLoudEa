from pydantic_settings import BaseSettings
from pathlib import Path
import sys
import os


def _default_db_path() -> str:
    r"""
    Return a stable, writable path for the SQLite database.
    - When running as a PyInstaller frozen bundle, use %APPDATA%\VirtualEA\app.db
      so the file persists across updates and doesn't land in the temp extraction dir.
    - In development, keep the old relative path for convenience.
    """
    if getattr(sys, "frozen", False):
        app_data = os.environ.get("APPDATA", os.path.expanduser("~"))
        db_dir = Path(app_data) / "VirtualEA"
        db_dir.mkdir(parents=True, exist_ok=True)
        return str(db_dir / "app.db")
    return str(Path(__file__).parent.parent / "database" / "app.db")


class Settings(BaseSettings):
    app_name:         str = "Virtual EA"
    debug:            bool = False
    db_path:          str = _default_db_path()
    ollama_base_url:  str = "http://localhost:11434"
    ollama_model:     str = "llama3.2:latest"
    log_level:        str = "INFO"

    # ── Week 2 additions ──────────────────────────────────────────────────────
    # Approval expiry (hours) — approvals older than this are auto-expired
    approval_expiry_hours: int = 24

    # Event log retention (days) — events older than this are pruned
    event_retention_days: int = 30

    # Max event log rows — cap before age-based pruning
    event_max_rows: int = 5_000

    # Whether to use mock providers (True = MockEmailProvider + MockCalendarProvider)
    # Set to False when real Graph providers are registered
    use_mock_providers: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
