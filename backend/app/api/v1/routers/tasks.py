"""Patient-facing task, calendar and completion endpoints.

Every route scopes to the authenticated patient's own records. Staff may read a
patient's tasks via /cases/{id}/tasks, but completion is a patient action only:
completion is self-reported, so it must come from the patient's own account.
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import CurrentUser, get_current_user, require_patient, resolve_self_patient
from app.db.session import get_db
from app.models.enums import TaskType
from app.schemas.common import OccurrenceResponse, TaskResponse
from app.security.rate_limit import limiter
from app.services import task_service

router = APIRouter(tags=["tasks"])

SELF_REPORT_NOTE = (
    "Completion is self-reported by the patient. It is not medical verification "
    "and it never changes a medication instruction."
)


class CompleteRequest(BaseModel):
    note: str | None = Field(default=None, max_length=300)


class CompletionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    task_id: int
    occurrence_key: str
    occurrence_date: date
    occurrence_slot: int
    completed_at: object
    source: str
    note: str | None = None


class CompleteResult(BaseModel):
    task: TaskResponse
    completion: CompletionResponse
    progress: dict
    notice: str = SELF_REPORT_NOTE


class ChecklistResponse(BaseModel):
    date: date
    timezone: str
    total: int
    completed: int
    occurrences: list[OccurrenceResponse]
    note: str


class CalendarDay(BaseModel):
    date: date
    total: int
    completed: int
    pending: int
    types: list[str]


@router.get("/tasks", response_model=list[TaskResponse], summary="My active tasks")
def my_tasks(
    task_type: TaskType | None = Query(default=None),
    current: CurrentUser = Depends(require_patient),
    db: Session = Depends(get_db),
) -> list[TaskResponse]:
    patient = resolve_self_patient(current, db)
    rows = task_service.active_tasks_for_patient(db, patient_id=patient.id)
    if task_type is not None:
        rows = [t for t in rows if t.task_type == task_type]
    return [TaskResponse.model_validate(t) for t in rows]


@router.get("/tasks/today", response_model=ChecklistResponse, summary="Today's checklist")
def todays_checklist(
    current: CurrentUser = Depends(require_patient), db: Session = Depends(get_db)
) -> ChecklistResponse:
    patient = resolve_self_patient(current, db)
    data = task_service.todays_checklist(db, patient=patient)
    return ChecklistResponse(
        date=data["date"],
        timezone=data["timezone"],
        total=data["total"],
        completed=data["completed"],
        note=data["note"],
        occurrences=[
            OccurrenceResponse(
                task_id=o.task_id,
                occurrence_key=o.occurrence_key,
                occurrence_date=o.occurrence_date,
                slot_index=o.slot_index,
                scheduled_time=o.scheduled_time,
                is_completed=o.is_completed,
                completed_at=o.completed_at,
                title=o.title,
                task_type=o.task_type.value,
                priority=o.priority,
                patient_friendly_text=o.patient_friendly_text,
                description=o.description,
                instruction_id=o.instruction_id,
            )
            for o in data["occurrences"]
        ],
    )


@router.get("/tasks/timeline", summary="Follow-up timeline")
def timeline(
    current: CurrentUser = Depends(require_patient), db: Session = Depends(get_db)
) -> list[dict]:
    patient = resolve_self_patient(current, db)
    return task_service.timeline_for_patient(db, patient_id=patient.id)


@router.get("/tasks/progress", summary="Plan progress computed from the database")
def progress(
    current: CurrentUser = Depends(require_patient), db: Session = Depends(get_db)
) -> dict:
    patient = resolve_self_patient(current, db)
    return task_service.plan_progress(db, patient_id=patient.id)


@router.get("/tasks/completions", summary="My completion history")
def completions(
    limit: int = Query(default=100, ge=1, le=500),
    current: CurrentUser = Depends(require_patient),
    db: Session = Depends(get_db),
) -> list[CompletionResponse]:
    patient = resolve_self_patient(current, db)
    rows = task_service.completion_history(db, patient_id=patient.id, limit=limit)
    return [CompletionResponse.model_validate(r) for r in rows]


@router.get("/tasks/{task_id}", response_model=TaskResponse, summary="One of my tasks")
def get_task(
    task_id: int,
    current: CurrentUser = Depends(require_patient),
    db: Session = Depends(get_db),
) -> TaskResponse:
    patient = resolve_self_patient(current, db)
    task = task_service.get_task_for_patient(db, task_id=task_id, patient_id=patient.id)
    return TaskResponse.model_validate(task)


@router.post(
    "/tasks/{task_id}/occurrences/{occurrence_id}/complete",
    response_model=CompleteResult,
    status_code=status.HTTP_201_CREATED,
    summary="Mark one occurrence as done (self-reported)",
)
def complete_occurrence(
    task_id: int,
    occurrence_id: str,
    payload: CompleteRequest | None = None,
    current: CurrentUser = Depends(require_patient),
    db: Session = Depends(get_db),
) -> CompleteResult:
    limiter.check(
        f"complete:{current.id}", get_settings().rate_limit_sensitive_per_minute
    )
    patient = resolve_self_patient(current, db)
    task, completion = task_service.complete_occurrence(
        db,
        task_id=task_id,
        occurrence_key_value=occurrence_id,
        patient=patient,
        user_id=current.id,
        note=(payload.note if payload else None),
    )
    return CompleteResult(
        task=TaskResponse.model_validate(task),
        completion=CompletionResponse.model_validate(completion),
        progress=task_service.plan_progress(db, patient_id=patient.id),
    )


@router.get("/calendar", response_model=list[CalendarDay], summary="Calendar day summary")
def calendar(
    start_date: date = Query(...),
    end_date: date = Query(...),
    current: CurrentUser = Depends(require_patient),
    db: Session = Depends(get_db),
) -> list[CalendarDay]:
    patient = resolve_self_patient(current, db)
    rows = task_service.calendar_summary(
        db, patient_id=patient.id, start=start_date, end=end_date
    )
    return [CalendarDay(**r) for r in rows]


@router.get(
    "/calendar/occurrences",
    response_model=list[OccurrenceResponse],
    summary="Occurrences on a given date range",
)
def calendar_occurrences(
    start_date: date = Query(...),
    end_date: date | None = Query(default=None),
    current: CurrentUser = Depends(require_patient),
    db: Session = Depends(get_db),
) -> list[OccurrenceResponse]:
    patient = resolve_self_patient(current, db)
    end = end_date or start_date
    rows = task_service.expand_occurrences(
        db, patient_id=patient.id, start=start_date, end=end
    )
    return [
        OccurrenceResponse(
            task_id=o.task_id,
            occurrence_key=o.occurrence_key,
            occurrence_date=o.occurrence_date,
            slot_index=o.slot_index,
            scheduled_time=o.scheduled_time,
            is_completed=o.is_completed,
            completed_at=o.completed_at,
            title=o.title,
            task_type=o.task_type.value,
            priority=o.priority,
            patient_friendly_text=o.patient_friendly_text,
            description=o.description,
            instruction_id=o.instruction_id,
        )
        for o in rows
    ]
