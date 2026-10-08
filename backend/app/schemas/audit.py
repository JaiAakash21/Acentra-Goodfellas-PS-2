from __future__ import annotations

from pydantic import BaseModel


class AuditEvent(BaseModel):
    audit_id: str
    actor_id: str
    actor_role: str
    action: str
    entity_type: str
    entity_id: str
    case_id: str | None = None
    previous_state: str | None = None
    new_state: str | None = None
    metadata: dict = {}
    sequence: int
