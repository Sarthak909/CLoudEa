"""
middleware/error_handler.py
───────────────────────────
Global exception → structured JSON response middleware.

Registers handlers on the FastAPI app for:
  • VirtualEAError subclasses  → structured error JSON
  • RequestValidationError     → 422 with field details
  • HTTPException              → passthrough (FastAPI default format)
  • Exception                  → generic 500

All error responses share this envelope:
    {
        "error": {
            "code":    "machine_readable_slug",
            "message": "Human-readable description"
        }
    }

Usage (main.py):
    from middleware.error_handler import register_error_handlers
    register_error_handlers(app)
"""

from __future__ import annotations

import logging
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from core.exceptions import VirtualEAError

logger = logging.getLogger(__name__)


def _error_body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


def register_error_handlers(app: FastAPI) -> None:
    """Attach all exception handlers to the given FastAPI application."""

    @app.exception_handler(VirtualEAError)
    async def handle_virtual_ea_error(
        request: Request, exc: VirtualEAError
    ) -> JSONResponse:
        logger.warning(
            "VirtualEAError [%s] %s — path=%s",
            exc.code,
            exc.message,
            request.url.path,
        )
        return JSONResponse(
            status_code=exc.http_status,
            content=_error_body(exc.code, exc.message),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Flatten Pydantic v2 error locations into readable strings
        details = [
            f"{' → '.join(str(loc) for loc in e['loc'])}: {e['msg']}"
            for e in exc.errors()
        ]
        logger.info("Request validation failed: %s", details)
        return JSONResponse(
            status_code=422,
            content=_error_body(
                "validation_error",
                "; ".join(details),
            ),
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body("http_error", exc.detail),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error(
            "Unhandled exception on %s: %s",
            request.url.path,
            exc,
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content=_error_body(
                "internal_error",
                "An unexpected server error occurred.",
            ),
        )
