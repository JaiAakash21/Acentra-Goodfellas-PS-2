from typing import Optional, Dict, Any, Union
from pydantic import BaseModel, Field


class AuditLogBase(BaseModel):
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
