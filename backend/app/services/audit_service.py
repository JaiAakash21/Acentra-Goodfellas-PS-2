from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Dict, Any

from app.schemas.audit import AuditEvent
from app.store import SERVER_TS, Op, create_op
from app.utils.common import new_id, next_sequence
from backend.app.integrations.firebase import get_db
from backend.app.security.audit_context import record_audit_event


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


# Member 4 Class Service
class AuditService:
    @staticmethod
    def list_logs(
        case_id: Optional[str] = None,
        entity: Optional[str] = None,
        actor: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Query append-only audit trail from Firestore.
        If case_id is specified, queries cases/{caseId}/audit; otherwise top-level audit collection.
        """
        db = get_db()
        if case_id:
            query = db.collection("cases").document(case_id).collection("audit")
        else:
            query = db.collection("audit")

        docs = [d.to_dict() for d in query.stream()]

        filtered = []
        for log in docs:
            if entity and log.get("entity") != entity:
                continue
            if actor and log.get("actor") != actor:
                continue
            filtered.append(log)

        filtered.sort(key=lambda x: str(x.get("timestamp", "")), reverse=True)
        return filtered[skip : skip + limit]
