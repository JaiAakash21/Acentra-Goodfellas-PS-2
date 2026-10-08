from fastapi import APIRouter, Depends, HTTPException
from backend.app.schemas.execution_summary import ExecutionSummaryRead
from backend.app.services.execution_summary_service import ExecutionSummaryService
from backend.app.services.case_service import CaseService
from backend.app.security.auth import get_current_user, CurrentUser
from backend.app.security.rbac import Role

router = APIRouter(tags=["Execution Summary"])


@router.get("/cases/{case_id}/execution-summary", response_model=ExecutionSummaryRead, summary="Get orchestration execution summary for a case")
def get_case_execution_summary(
    case_id: str,
    current_user: CurrentUser = Depends(get_current_user),
):
    case = CaseService.get_case_by_id(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Discharge case not found")

    # Patient isolation
    if current_user.role == Role.PATIENT:
        if current_user.patient_id and current_user.patient_id != case["patient_id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        if not current_user.patient_id and current_user.user_id != case["patient_id"]:
            raise HTTPException(status_code=403, detail="Access denied")

    summary = ExecutionSummaryService.get_summary_by_case(case_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Execution summary not found")
    return summary
