from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.dependencies import get_current_user, get_store_dep
from app.services import audit_service
from app.services import authorization_service as authz
from app.utils.common import ok

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/{case_id}")
def case_audit(case_id: Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{3,40}$")], user=Depends(get_current_user),
               store=Depends(get_store_dep)):
    authz.require_roles(user, "COORDINATOR", "REVIEWER", "ADMIN")  # patients never read audit logs
    authz.get_case_for(store, user, case_id)
    return ok({"case_id": case_id, "events": audit_service.list_audit(store, case_id)})
