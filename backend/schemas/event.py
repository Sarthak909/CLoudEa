"""
schemas/event.py  (extended from Week 1)
─────────────────────────────────────────
Added event_weight to EventOut — backward-compatible (defaults to 0).
"""

from pydantic import BaseModel, Field
from datetime import datetime


class EventOut(BaseModel):
    id:           int
    event_type:   str
    payload:      str | None
    status:       str
    event_weight: int = 0
    created_at:   datetime

    model_config = {"from_attributes": True}
