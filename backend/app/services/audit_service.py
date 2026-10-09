"""Append-only audit logging.

Writes go through `record()` only. There is no update or delete path in the
application for `audit_logs`, and metadata is minimised: identifiers and short
labels, never raw clinical text or secrets.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import correlation_id_ctx, get_logger, redact
from app.models.enums import AuditAction
from app.models.ops import AuditLog

logger = get_logger("carebridge.audit")

_MAX_SUMMARY = 500
_ALLOWED_META_VALUE_LEN = 200


def _clean_meta(meta: dict[str, Any] | None) -> dict[str, Any] | None:
    if not meta:
        return None
    cleaned: dict[str, Any] = {}
    for key, value in meta.items():
        if key.lower() in {"password", "token", "secret", "api_key", "prompt"}:
            continue
        if isinstance(value, str):
            cleaned[key] = redact(value)[:_ALLOWED_META_VALUE_LEN]
        elif isinstance(value, (int, float, bool)) or value is None:
            cleaned[key] = value
        elif isinstance(value, (list, tuple)):
            cleaned[key] = [
                redact(str(v))[:_ALLOWED_META_VALUE_LEN] for v in list(value)[:25]
            ]
        else:
            cleaned[key] = redact(str(value))[:_ALLOWED_META_VALUE_LEN]
    return cleaned or None


def record(
    db: Session,
    *,
    action: AuditAction,
    summary: str,
    actor_user_id: int | None = None,
    actor_role: str | None = None,
    actor_label: str | None = None,
    hospital_id: int | None = None,
    patient_id: int | None = None,
    object_type: str | None = None,
    object_id: str | int | None = None,
    meta: dict[str, Any] | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    success: bool = True,
) -> AuditLog:
    """Append one audit event to the open transaction.

    The caller commits. That keeps the audit event atomic with the action it
    describes: if the action rolls back, so does its log entry.
    """
    entry = AuditLog(
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        action=action,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        actor_label=(actor_label or "")[:160] or None,
        hospital_id=hospital_id,
        patient_id=patient_id,
        object_type=object_type,
        object_id=str(object_id) if object_id is not None else None,
        summary=redact(summary)[:_MAX_SUMMARY],
        meta=_clean_meta(meta),
        ip_address=ip_address,
        user_agent=(user_agent or "")[:255] or None,
        correlation_id=correlation_id_ctx.get(),
        success=success,
    )
    db.add(entry)
    db.flush()
    logger.info(
        "audit event",
        extra={"event": action.value, "status": "ok" if success else "denied"},
    )
    return entry
