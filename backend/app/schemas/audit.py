from __future__ import annotations

from typing import Optional, Dict, Any, Union
from pydantic import BaseModel, ConfigDict, Field


class AuditEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")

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
    sequence: int = 1


class AuditLogBase(BaseModel):
    model_config = ConfigDict(extra="ignore")

    actor: str
    role: str
    event: str
    entity: str
    entityId: str
    caseId: Optional[str] = None
    previous_state: Optional[Dict[str, Any]] = None
    new_state: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class AuditLogCreate(AuditLogBase):
    pass


class AuditLogRead(AuditLogBase):
    id: str
    timestamp: str

    model_config = ConfigDict(extra="ignore")
