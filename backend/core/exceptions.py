"""
core/exceptions.py
──────────────────
Custom exception hierarchy for Virtual EA backend.

All application exceptions inherit from VirtualEAError which carries:
  • message  — human-readable string
  • code     — machine-readable slug (for structured API responses)
  • http_status — maps to HTTP response status code

Raise these from service layer. The global middleware in
middleware/error_handler.py converts them to structured JSON automatically.
"""

from __future__ import annotations


# ─────────────────────────────────────────
# Base
# ─────────────────────────────────────────

class VirtualEAError(Exception):
    """Root exception for all Virtual EA application errors."""

    code: str = "internal_error"
    http_status: int = 500

    def __init__(self, message: str = "An unexpected error occurred.") -> None:
        super().__init__(message)
        self.message = message

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(code={self.code!r}, message={self.message!r})"


# ─────────────────────────────────────────
# Domain Errors
# ─────────────────────────────────────────

class NotFoundError(VirtualEAError):
    """Resource does not exist in the database."""
    code = "not_found"
    http_status = 404

    def __init__(self, resource: str, id: str | int) -> None:
        super().__init__(f"{resource} with id={id!r} not found.")
        self.resource = resource
        self.resource_id = id


class ValidationError(VirtualEAError):
    """Business-level validation failure (separate from Pydantic schema validation)."""
    code = "validation_error"
    http_status = 422

    def __init__(self, message: str) -> None:
        super().__init__(message)


class ConflictError(VirtualEAError):
    """State conflict — e.g. trying to approve an already-approved record."""
    code = "conflict"
    http_status = 409

    def __init__(self, message: str) -> None:
        super().__init__(message)


# ─────────────────────────────────────────
# Provider / Infrastructure Errors
# ─────────────────────────────────────────

class ProviderUnavailableError(VirtualEAError):
    """An external provider (Ollama, Graph API, etc.) is unreachable."""
    code = "provider_unavailable"
    http_status = 503

    def __init__(self, provider: str, reason: str = "") -> None:
        msg = f"Provider '{provider}' is unavailable."
        if reason:
            msg += f" Reason: {reason}"
        super().__init__(msg)
        self.provider = provider


class ProviderNotRegisteredError(VirtualEAError):
    """A required provider has not been registered in the ProviderRegistry."""
    code = "provider_not_registered"
    http_status = 503

    def __init__(self, provider_type: str) -> None:
        super().__init__(
            f"No provider registered for '{provider_type}'. "
            f"Register one via ProviderRegistry before making requests."
        )
        self.provider_type = provider_type


class DatabaseError(VirtualEAError):
    """Wraps unexpected SQLAlchemy / database errors."""
    code = "database_error"
    http_status = 500

    def __init__(self, message: str = "A database error occurred.") -> None:
        super().__init__(message)


# ─────────────────────────────────────────
# Workflow Errors
# ─────────────────────────────────────────

class WorkflowError(VirtualEAError):
    """Generic workflow execution failure."""
    code = "workflow_error"
    http_status = 500

    def __init__(self, workflow: str, reason: str) -> None:
        super().__init__(f"Workflow '{workflow}' failed: {reason}")
        self.workflow = workflow


class ApprovalError(VirtualEAError):
    """Approval state machine violation."""
    code = "approval_error"
    http_status = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
