from __future__ import annotations

from dataclasses import dataclass

from app.schemas.audit import AuditEvent
from app.store import SERVER_TS, Op, create_op
from app.utils.common import new_id, next_sequence


@dataclass(frozen=True)
class Actor:
    actor_id: str
    role: str


SYSTEM = Actor("SYSTEM", "SYSTEM")
VOICE_AGENT = Actor("VOICE_AGENT", "VOICE_AGENT")


def audit_op(actor: Actor, action: str, entity_type: str, entity_id: str, case_id: str | None,
             previous_state: str | None = None, new_state: str | None = None,
             metadata: dict | None = None) -> Op:
    """Audit entries are create-only (never updated/deleted through the API). Metadata must stay
    minimal - never put discharge text or credentials here."""
    audit_id = new_id("AUD")
    ev = AuditEvent(audit_id=audit_id, actor_id=actor.actor_id, actor_role=actor.role, action=action,
                    entity_type=entity_type, entity_id=entity_id, case_id=case_id,
                    previous_state=previous_state, new_state=new_state, metadata=metadata or {},
                    sequence=next_sequence()).model_dump(mode="json")
    ev["timestamp"] = SERVER_TS
    return create_op(f"audit_logs/{audit_id}", ev)


def list_audit(store, case_id: str) -> list[dict]:
    return sorted(store.list("audit_logs", {"case_id": case_id}), key=lambda e: e["sequence"])
