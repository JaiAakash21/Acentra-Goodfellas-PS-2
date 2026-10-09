"""Pipeline run status lookups."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, assert_hospital_scope, require_staff
from app.db.session import get_db
from app.schemas.common import AgentRunResponse
from app.services import case_service, pipeline_service

router = APIRouter(prefix="/agent-runs", tags=["pipeline"])


@router.get("/{run_id}", response_model=AgentRunResponse, summary="Pipeline run status")
def get_run(
    run_id: int,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AgentRunResponse:
    run = pipeline_service.get_run(db, run_id)
    case = case_service.get_case(db, run.case_id)
    assert_hospital_scope(current, case.hospital_id)
    response = AgentRunResponse.model_validate(run)
    response.progress = pipeline_service.run_progress(run)
    return response
