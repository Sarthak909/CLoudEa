"""
utils/id_gen.py
───────────────
UUID helper utilities.

Provides short, URL-safe unique identifiers used as draft_id, run_id, etc.
Uses standard library uuid to avoid any additional dependencies.
"""

from __future__ import annotations

import uuid


def new_id() -> str:
    """
    Return a new random UUID4 as a compact hex string (32 chars, no dashes).
    Example: 'a3f1c2d4e5b6708192a3b4c5d6e7f801'
    """
    return uuid.uuid4().hex


def new_prefixed_id(prefix: str) -> str:
    """
    Return a prefixed ID for readability in logs.
    Example: new_prefixed_id("draft") → "draft_a3f1c2d4e5b6708192a3b4c5d6e7f801"
    """
    return f"{prefix}_{uuid.uuid4().hex}"
