from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.db.session import get_db
from backend.app.schemas.case import CaseCreate, CaseRead, CaseUpdate
from backend.app.services.case_service import CaseService
from backend.app.security.auth import get_current_user, CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.security.audit_context import record_audit_event
from backend.app.integrations.firestore import firestore_client

router = APIRouter(prefix="/cases", tags=["Cases"])


@router.get("", response_model=List[CaseRead], summary="List discharge coordination cases")
def list_cases(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.CLINICIAN, Role.COORDINATOR])),
):
    record_audit_event(
        db=db,
        user=current_user,
        action="cases:list",
        resource_type="cases",
        details=f"Listed cases skip={skip}, limit={limit}",
    )
    return CaseService.list_cases(db, skip=skip, limit=limit)


@router.post("", response_model=CaseRead, status_code=status.HTTP_201_CREATED, summary="Create a new discharge case")
def create_case(
    case_in: CaseCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.CLINICIAN, Role.COORDINATOR])),
):
    case = CaseService.create_case(db, case_in)
    record_audit_event(
        db=db,
        user=current_user,
        action="cases:create",
        resource_type="case",
        resource_id=case.id,
        details=f"Created case for synthetic patient {case.patient_id}",
    )
    firestore_client.project_case_update(case.id, {"status": case.status, "patient_id": case.patient_id})
    return case


@router.get("/{case_id}", response_model=CaseRead, summary="Get case details by ID")
def get_case(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    case = CaseService.get_case_by_id(db, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Discharge case not found")
    
    # Enforce minimum-necessary access: patient can only view their own case
    if current_user.role == Role.PATIENT and current_user.patient_id != case.patient_id:
        raise HTTPException(status_code=403, detail="Access denied to requested case record")

    record_audit_event(
        db=db,
        user=current_user,
        action="cases:read",
        resource_type="case",
        resource_id=case_id,
    )
    return case


@router.patch("/{case_id}", response_model=CaseRead, summary="Update case details or status")
def update_case(
    case_id: str,
    case_update: CaseUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.CLINICIAN, Role.COORDINATOR])),
):
    updated = CaseService.update_case(db, case_id, case_update)
    if not updated:
        raise HTTPException(status_code=404, detail="Discharge case not found")
    
    record_audit_event(
        db=db,
        user=current_user,
        action="cases:update",
        resource_type="case",
        resource_id=case_id,
        details=f"Updated fields: {list(case_update.model_dump(exclude_unset=True).keys())}",
    )
    firestore_client.project_case_update(case_id, {"status": updated.status})
    return updated
