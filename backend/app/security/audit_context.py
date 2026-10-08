from typing import Optional
from sqlalchemy.orm import Session
from backend.app.models.audit import AuditLog
from backend.app.security.auth import CurrentUser


def record_audit_event(
    db: Session,
    user: CurrentUser,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    """
    Persist an audit event for compliance and minimum-necessary access verification.
    """
    audit_entry = AuditLog(
        user_id=user.user_id,
        user_role=user.role.value,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=ip_address,
    )
    db.add(audit_entry)
    db.commit()
    db.refresh(audit_entry)
    return audit_entry
