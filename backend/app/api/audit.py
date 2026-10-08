from typing import List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.db.session import get_db
from backend.app.schemas.audit import AuditLogRead
from backend.app.services.audit_service import AuditService
from backend.app.security.auth import CurrentUser, require_roles
from backend.app.security.rbac import Role

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("", response_model=List[AuditLogRead], summary="Retrieve system and clinical audit trail")
def list_audit_logs(
    user_id: Optional[str] = None,
    resource_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.CLINICIAN])),
):
    """
    Retrieve audit trail. Strictly restricted to administrative and clinical governance.
    """
    return AuditService.list_logs(
        db, user_id=user_id, resource_type=resource_type, skip=skip, limit=limit
    )
