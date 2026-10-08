import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from backend.app.integrations.firebase import get_db
from backend.app.security.auth import CurrentUser

# Sensitive keys that must NEVER be written to audit logs
SENSITIVE_KEYS = {
    "password", "token", "id_token", "access_token", "secret",
    "secret_key", "api_key", "private_key", "credentials", "service_account"
}


def sanitize_audit_data(data: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Strip any secret or sensitive authentication material from audit payloads."""
    if not data:
        return None
    sanitized = {}
    for k, v in data.items():
        if k.lower() in SENSITIVE_KEYS:
            sanitized[k] = "[REDACTED]"
        elif isinstance(v, dict):
            sanitized[k] = sanitize_audit_data(v)
        else:
            sanitized[k] = v
    return sanitized


def record_audit_event(
    actor: str,
    role: str,
    event: str,
    entity: str,
    entity_id: str,
    case_id: Optional[str] = None,
    previous_state: Optional[Dict[str, Any]] = None,
    new_state: Optional[Dict[str, Any]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Append-only audit event in Firestore.
    Written to cases/{caseId}/audit/{eventId} if case_id is provided,
    and also to top-level collection 'audit/{eventId}'.
    Audit logs cannot be updated or deleted.
    """
    db = get_db()
    event_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()

    audit_doc = {
        "id": event_id,
        "actor": actor,
        "role": str(role),
        "event": event,
        "entity": entity,
        "entityId": entity_id,
        "caseId": case_id,
        "timestamp": now_iso,
        "previous_state": sanitize_audit_data(previous_state),
        "new_state": sanitize_audit_data(new_state),
        "metadata": sanitize_audit_data(metadata or {}),
    }

    # 1. Store in subcollection cases/{caseId}/audit/{eventId} if case_id present
    if case_id:
        try:
            db.collection("cases").document(case_id).collection("audit").document(event_id).set(audit_doc)
        except Exception:
            pass

    # 2. Store in top-level audit collection for global administrative lookup
    try:
        db.collection("audit").document(event_id).set(audit_doc)
    except Exception:
        pass

    return audit_doc
