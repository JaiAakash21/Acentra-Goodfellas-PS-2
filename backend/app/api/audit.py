from typing import List, Optional
from fastapi import APIRouter, Depends
from backend.app.schemas.audit import AuditLogRead
from backend.app.services.audit_service import AuditService
from backend.app.security.auth import CurrentUser, require_roles
from backend.app.security.rbac import Role

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("", response_model=List[AuditLogRead], summary="Retrieve system and clinical audit trail")
def list_audit_logs(
    case_id: Optional[str] = None,
    entity: Optional[str] = None,
    actor: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.REVIEWER, Role.COORDINATOR])),
):
    """
    Retrieve append-only audit trail from Firestore.
    Strictly restricted to administrative and clinical governance.
    """
    return AuditService.list_logs(
        case_id=case_id,
        entity=entity,
        actor=actor,
        skip=skip,
        limit=limit,
    )
