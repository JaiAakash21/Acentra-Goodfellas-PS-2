"""Case, document and pipeline-run endpoints.

Roles: HOSPITAL_AUTHORITY (own hospital scope) and ADMIN (all). Patients reach
their plan through /patients and /tasks, never through case internals.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.deps import (
    CurrentUser,
    assert_hospital_scope,
    client_ip,
    require_staff,
)
from app.core.errors import ValidationFailedError
from app.db.session import get_db
from app.models.clinical import DischargeCase, DischargeDocument, ExtractedInstruction
from app.models.enums import CaseStatus
from app.schemas.common import (
    AgentRunResponse,
    InstructionResponse,
    Page,
    TaskResponse,
)
from app.security.rate_limit import limiter
from app.services import case_service, pipeline_service, task_service

router = APIRouter(prefix="/cases", tags=["cases"])


class CaseCreateRequest(BaseModel):
    patient_id: int
    hospital_id: int
    primary_diagnosis_text: str | None = Field(default=None, max_length=400)
    department: str | None = Field(default=None, max_length=120)


class PatientBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    synthetic_mrn: str
    preferred_language: str
    timezone: str
    city: str | None = None


class CaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    case_reference: str
    patient_id: int
    hospital_id: int
    status: str
    primary_diagnosis_text: str | None = None
    admission_date: Any = None
    discharge_date: Any = None
    discharge_date_source: str | None = None
    attending_clinician_text: str | None = None
    department: str | None = None
    plan_published_at: Any = None
    is_synthetic: bool
    created_at: Any = None
    patient: PatientBrief | None = None
    hospital_name: str | None = None


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    case_id: int
    original_filename: str
    mime_type: str
    size_bytes: int
    content_hash: str
    page_count: int | None = None
    text_extraction_method: str
    created_at: Any = None


class DocumentDetailResponse(DocumentResponse):
    extracted_text: str
    section_map: list[dict[str, Any]] | None = None


class PipelineRunRequest(BaseModel):
    document_id: int | None = None
    force: bool = False
    idempotency_key: str | None = Field(default=None, max_length=100)


class CaseTaskResponse(TaskResponse):
    patient_completion_count: int = 0
    latest_patient_completion_at: datetime | None = None
    latest_patient_completion_date: date | None = None


def _to_case_response(case: DischargeCase) -> CaseResponse:
    payload = CaseResponse.model_validate(case)
    if case.hospital is not None:
        payload.hospital_name = case.hospital.name
    return payload


def _scoped_hospital_ids(current: CurrentUser) -> list[int] | None:
    """Admins see everything; hospital staff see only their own hospitals."""
    return None if current.is_admin else current.hospital_ids


@router.get("", response_model=Page[CaseResponse], summary="List cases in scope")
def list_cases(
    status_filter: CaseStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> Page[CaseResponse]:
    rows, total = case_service.list_cases(
        db,
        hospital_ids=_scoped_hospital_ids(current),
        status=status_filter,
        search=search,
        limit=limit,
        offset=offset,
    )
    return Page[CaseResponse](
        items=[_to_case_response(c) for c in rows], total=total, limit=limit, offset=offset
    )


@router.get("/metrics", summary="Case metrics for the dashboard")
def metrics(
    current: CurrentUser = Depends(require_staff), db: Session = Depends(get_db)
) -> dict:
    return case_service.case_metrics(db, hospital_ids=_scoped_hospital_ids(current))


@router.post(
    "", response_model=CaseResponse, status_code=status.HTTP_201_CREATED, summary="Create a case"
)
def create_case(
    payload: CaseCreateRequest,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> CaseResponse:
    assert_hospital_scope(current, payload.hospital_id)
    case = case_service.create_case(
        db,
        patient_id=payload.patient_id,
        hospital_id=payload.hospital_id,
        actor_user_id=current.id,
        actor_role=current.role.value,
        primary_diagnosis_text=payload.primary_diagnosis_text,
        department=payload.department,
    )
    return _to_case_response(case_service.get_case(db, case.id))


@router.get("/{case_id}", response_model=CaseResponse, summary="Get one case")
def get_case(
    case_id: int,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> CaseResponse:
    case = case_service.get_case(db, case_id)
    assert_hospital_scope(current, case.hospital_id)
    return _to_case_response(case)


@router.get(
    "/{case_id}/documents",
    response_model=list[DocumentResponse],
    summary="List uploaded summaries",
)
def list_documents(
    case_id: int,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[DocumentResponse]:
    case = case_service.get_case(db, case_id)
    assert_hospital_scope(current, case.hospital_id)
    rows = db.execute(
        select(DischargeDocument)
        .where(DischargeDocument.case_id == case_id)
        .order_by(DischargeDocument.id.desc())
    ).scalars().all()
    return [DocumentResponse.model_validate(d) for d in rows]


@router.get(
    "/{case_id}/documents/{document_id}",
    response_model=DocumentDetailResponse,
    summary="Raw text preview of an uploaded summary",
)
def get_document(
    case_id: int,
    document_id: int,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> DocumentDetailResponse:
    case = case_service.get_case(db, case_id)
    assert_hospital_scope(current, case.hospital_id)
    document = db.get(DischargeDocument, document_id)
    if document is None or document.case_id != case_id:
        raise ValidationFailedError("Document not found for this case.")
    return DocumentDetailResponse.model_validate(document)


@router.post(
    "/{case_id}/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a synthetic discharge summary (.txt or .pdf)",
)
async def upload_document(
    case_id: int,
    request: Request,
    file: UploadFile = File(...),
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    limiter.check(
        f"upload:{current.id}", get_settings().rate_limit_sensitive_per_minute
    )
    case = case_service.get_case(db, case_id)
    assert_hospital_scope(current, case.hospital_id)

    raw = await file.read()
    if len(raw) > get_settings().upload_max_bytes:
        raise ValidationFailedError(
            f"File exceeds the {get_settings().upload_max_mb} MB limit."
        )

    document = case_service.upload_document(
        db,
        case=case,
        raw_bytes=raw,
        filename=file.filename or "discharge_summary.txt",
        content_type=file.content_type,
        actor_user_id=current.id,
        actor_role=current.role.value,
    )
    return DocumentResponse.model_validate(document)


@router.post(
    "/{case_id}/pipeline-runs",
    response_model=AgentRunResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Run the agent pipeline over a case document",
)
def start_pipeline(
    case_id: int,
    payload: PipelineRunRequest | None = None,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> AgentRunResponse:
    limiter.check(f"pipeline:{current.id}", get_settings().rate_limit_sensitive_per_minute)
    case = case_service.get_case(db, case_id)
    assert_hospital_scope(current, case.hospital_id)

    body = payload or PipelineRunRequest()
    if body.document_id is not None:
        document = db.get(DischargeDocument, body.document_id)
        if document is None or document.case_id != case_id:
            raise ValidationFailedError("Document not found for this case.")
    else:
        document = case_service.latest_document(db, case_id)
        if document is None:
            raise ValidationFailedError(
                "Upload a discharge summary before running the pipeline."
            )

    run = pipeline_service.execute_pipeline(
        db,
        case=case,
        document=document,
        actor_user_id=current.id,
        actor_role=current.role.value,
        idempotency_key=body.idempotency_key,
        force=body.force,
    )
    response = AgentRunResponse.model_validate(run)
    response.progress = pipeline_service.run_progress(run)
    return response


@router.get(
    "/{case_id}/runs",
    response_model=list[AgentRunResponse],
    summary="Pipeline run history for a case",
)
def list_runs(
    case_id: int,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[AgentRunResponse]:
    from app.models.clinical import AgentRun

    case = case_service.get_case(db, case_id)
    assert_hospital_scope(current, case.hospital_id)
    rows = db.execute(
        select(AgentRun).where(AgentRun.case_id == case_id).order_by(AgentRun.id.desc())
    ).scalars().all()
    out = []
    for run in rows:
        item = AgentRunResponse.model_validate(run)
        item.progress = pipeline_service.run_progress(run)
        out.append(item)
    return out


@router.get(
    "/{case_id}/instructions",
    response_model=list[InstructionResponse],
    summary="Extracted instructions with evidence",
)
def list_instructions(
    case_id: int,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[InstructionResponse]:
    case = case_service.get_case(db, case_id)
    assert_hospital_scope(current, case.hospital_id)
    rows = db.execute(
        select(ExtractedInstruction)
        .options(selectinload(ExtractedInstruction.evidence))
        .where(ExtractedInstruction.case_id == case_id)
        .order_by(ExtractedInstruction.id)
    ).scalars().all()
    return [InstructionResponse.model_validate(i) for i in rows]


@router.get(
    "/{case_id}/tasks", response_model=list[CaseTaskResponse], summary="Tasks for a case"
)
def list_case_tasks(
    case_id: int,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[CaseTaskResponse]:
    case = case_service.get_case(db, case_id)
    assert_hospital_scope(current, case.hospital_id)
    rows = task_service.tasks_for_case(db, case_id=case_id)
    responses: list[CaseTaskResponse] = []
    for task in rows:
        response = CaseTaskResponse.model_validate(task)
        response.patient_completion_count = len(task.completions)
        latest_completion = max(
            task.completions, key=lambda completion: completion.completed_at, default=None
        )
        if latest_completion is not None:
            response.latest_patient_completion_at = latest_completion.completed_at
            response.latest_patient_completion_date = latest_completion.occurrence_date
        responses.append(response)
    return responses
