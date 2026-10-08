from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.db.session import get_db
from backend.app.schemas.execution_summary import ExecutionSummaryRead
from backend.app.services.execution_summary_service import ExecutionSummaryService
from backend.app.security.auth import get_current_user, CurrentUser

router = APIRouter(prefix="/execution-summary", tags=["Execution Summary"])


@router.get("/{case_id}", response_model=ExecutionSummaryRead, summary="Get orchestration execution summary for a case")
def get_case_execution_summary(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    summary = ExecutionSummaryService.get_summary_by_case(db, case_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Execution summary not found for case")
    return summary
