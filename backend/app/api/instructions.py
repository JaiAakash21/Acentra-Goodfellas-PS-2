from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.schemas.instruction import InstructionCreate, InstructionRead
from backend.app.services.instruction_service import InstructionService
from backend.app.services.case_service import CaseService
from backend.app.security.auth import get_current_user, CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.security.audit_context import record_audit_event

router = APIRouter(tags=["Instructions"])


@router.post("/cases/{case_id}/instructions", response_model=InstructionRead, status_code=status.HTTP_201_CREATED, summary="Create a clinical instruction for a case")
def create_instruction(
    case_id: str,
    instruction_in: InstructionCreate,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR, Role.REVIEWER])),
):
    case = CaseService.get_case_by_id(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    instruction = InstructionService.create_instruction(case_id, instruction_in)
    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="instructions:create",
        entity="instruction",
        entity_id=instruction["id"],
        case_id=case_id,
        metadata={"category": instruction["category"], "title": instruction["title"]},
    )
    return instruction


@router.get("/cases/{case_id}/instructions", response_model=List[InstructionRead], summary="List all clinical instructions for a case")
def list_instructions(
    case_id: str,
    current_user: CurrentUser = Depends(get_current_user),
):
    case = CaseService.get_case_by_id(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Patient isolation
    if current_user.role == Role.PATIENT:
        if current_user.patient_id and current_user.patient_id != case["patient_id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        if not current_user.patient_id and current_user.user_id != case["patient_id"]:
            raise HTTPException(status_code=403, detail="Access denied")

    return InstructionService.list_instructions_by_case(case_id)


@router.get("/cases/{case_id}/instructions/{instruction_id}", response_model=InstructionRead, summary="Get single clinical instruction")
def get_instruction(
    case_id: str,
    instruction_id: str,
    current_user: CurrentUser = Depends(get_current_user),
):
    case = CaseService.get_case_by_id(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    if current_user.role == Role.PATIENT:
        if current_user.patient_id and current_user.patient_id != case["patient_id"]:
            raise HTTPException(status_code=403, detail="Access denied")

    instruction = InstructionService.get_instruction_by_id(case_id, instruction_id)
    if not instruction:
        raise HTTPException(status_code=404, detail="Instruction not found")
    return instruction
