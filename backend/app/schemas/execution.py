from __future__ import annotations

from pydantic import BaseModel

from app.models.enums import EventType


class ExecutionEvent(BaseModel):
    event_id: str
    case_id: str
    task_id: str | None = None
    event_type: EventType
    actor: str
    actor_id: str | None = None
    from_status: str | None = None
    to_status: str | None = None
    metadata: dict = {}
    sequence: int
