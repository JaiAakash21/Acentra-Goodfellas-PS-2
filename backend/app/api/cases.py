from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.schemas.case import CaseCreate, CaseRead, CaseUpdate
from backend.app.services.case_service import CaseService
from backend.app.security.auth import get_current_user, CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.security.audit_context import record_audit_event

router = APIRouter(prefix="/cases", tags=["Cases"])


@router.get("", response_model=List[CaseRead], summary="List discharge coordination cases")
def list_cases(
    skip: int = 0,
    limit: int = 50,
    current_user: CurrentUser = Depends(get_current_user),
):
    # Enforce patient isolation: patient only receives their own cases
    patient_filter = current_user.patient_id if current_user.role == Role.PATIENT else None
    
    cases = CaseService.list_cases(skip=skip, limit=limit, patient_id=patient_filter)
    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="cases:list",
        entity="cases",
        entity_id="all",
        metadata={"skip": skip, "limit": limit, "patient_filter": patient_filter},
    )
    return cases


@router.post("", response_model=CaseRead, status_code=status.HTTP_201_CREATED, summary="Create a new discharge case")
def create_case(
    case_in: CaseCreate,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR])),
):
    case = CaseService.create_case(case_in)
    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="cases:create",
        entity="case",
        entity_id=case["id"],
        case_id=case["id"],
        new_state={"status": case.get("status"), "patient_id": case.get("patient_id")},
        metadata={"primary_diagnosis": case.get("primary_diagnosis")},
    )
    return case


@router.get("/{case_id}", response_model=CaseRead, summary="Get case details by ID")
def get_case(
    case_id: str,
    current_user: CurrentUser = Depends(get_current_user),
):
    case = CaseService.get_case_by_id(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Discharge case not found")

    # Enforce patient isolation: patient can only view their own case
    if current_user.role == Role.PATIENT:
        if current_user.patient_id and current_user.patient_id != case["patient_id"]:
            raise HTTPException(status_code=403, detail="Access denied: patient cannot access other patient records")
        if not current_user.patient_id and current_user.user_id != case["patient_id"]:
            raise HTTPException(status_code=403, detail="Access denied: patient cannot access other patient records")

    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="cases:read",
        entity="case",
        entity_id=case_id,
        case_id=case_id,
    )
    return case


@router.patch("/{case_id}", response_model=CaseRead, summary="Update case details or status")
def update_case(
    case_id: str,
    case_update: CaseUpdate,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR, Role.REVIEWER])),
):
    previous_case = CaseService.get_case_by_id(case_id)
    if not previous_case:
        raise HTTPException(status_code=404, detail="Discharge case not found")

    updated = CaseService.update_case(case_id, case_update)
    if not updated:
        raise HTTPException(status_code=404, detail="Discharge case not found")

    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="cases:update",
        entity="case",
        entity_id=case_id,
        case_id=case_id,
        previous_state={"status": previous_case.get("status")},
        new_state={"status": updated.get("status")},
        metadata={"updated_fields": list(case_update.model_dump(exclude_unset=True).keys())},
    )
    return updated
