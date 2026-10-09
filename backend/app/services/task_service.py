"""Tasks, occurrences, calendar and self-reported completion.

Only tasks with `is_active = True` are ever returned to a patient. Completion
writes a `task_completions` row inside a transaction; the unique constraint on
(task_id, occurrence_key) is what actually prevents a double tick, so a race
between two requests ends with one row, not two.

Checking a box never alters the underlying medication instruction.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.agents.coordinator import occurrence_dates, occurrence_key, slots_for
from app.agents.date_rules import today_in_timezone
from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationFailedError
from app.core.logging import get_logger
from app.models.clinical import DischargeCase
from app.models.enums import AuditAction, RecurrenceRule, TaskStatus, TaskType
from app.models.identity import Patient
from app.models.tasks import CareTask, TaskCompletion
from app.services import audit_service

logger = get_logger("carebridge.tasks")

MAX_WINDOW_DAYS = 120


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@dataclass
class Occurrence:
    task_id: int
    occurrence_key: str
    occurrence_date: date
    slot_index: int
    scheduled_time: time | None
    is_completed: bool
    completed_at: datetime | None
    title: str
    task_type: TaskType
    priority: str
    patient_friendly_text: dict | None
    description: str
    instruction_id: int | None


def _parse_slot(value: str | None) -> time | None:
    if not value:
        return None
    try:
        hour, minute = value.split(":")
        return time(int(hour), int(minute))
    except (ValueError, AttributeError):
        return None


def active_tasks_for_patient(
    db: Session, *, patient_id: int, case_id: int | None = None
) -> list[CareTask]:
    stmt = (
        select(CareTask)
        .where(CareTask.patient_id == patient_id, CareTask.is_active.is_(True))
        .order_by(CareTask.due_date.is_(None), CareTask.due_date, CareTask.id)
    )
    if case_id is not None:
        stmt = stmt.where(CareTask.case_id == case_id)
    return list(db.execute(stmt).scalars().all())


def tasks_for_case(
    db: Session, *, case_id: int, include_inactive: bool = True
) -> list[CareTask]:
    stmt = (
        select(CareTask)
        .options(
            selectinload(CareTask.instruction),
            selectinload(CareTask.completions),
        )
        .where(CareTask.case_id == case_id)
    )
    if not include_inactive:
        stmt = stmt.where(CareTask.is_active.is_(True))
    return list(
        db.execute(
            stmt.order_by(CareTask.due_date.is_(None), CareTask.due_date, CareTask.id)
        ).scalars().all()
    )


def _completion_index(
    db: Session, *, task_ids: list[int], start: date, end: date
) -> dict[tuple[int, str], TaskCompletion]:
    if not task_ids:
        return {}
    rows = db.execute(
        select(TaskCompletion).where(
            TaskCompletion.task_id.in_(task_ids),
            TaskCompletion.occurrence_date >= start,
            TaskCompletion.occurrence_date <= end,
        )
    ).scalars().all()
    return {(r.task_id, r.occurrence_key): r for r in rows}


def expand_occurrences(
    db: Session,
    *,
    patient_id: int,
    start: date,
    end: date,
    task_types: list[TaskType] | None = None,
) -> list[Occurrence]:
    """Expand active tasks into dated occurrences inside a bounded window."""
    if end < start:
        raise ValidationFailedError("end_date must not be before start_date.")
    if (end - start).days > MAX_WINDOW_DAYS:
        raise ValidationFailedError(
            f"Date range is limited to {MAX_WINDOW_DAYS} days.",
            details={"requested_days": (end - start).days},
        )

    tasks = active_tasks_for_patient(db, patient_id=patient_id)
    if task_types:
        tasks = [t for t in tasks if t.task_type in task_types]

    completions = _completion_index(
        db, task_ids=[t.id for t in tasks], start=start, end=end
    )

    out: list[Occurrence] = []
    for task in tasks:
        days = occurrence_dates(
            recurrence=task.recurrence,
            start=task.recurrence_start_date,
            end=task.recurrence_end_date,
            due_date=task.due_date,
            window_start=start,
            window_end=end,
        )
        slots = slots_for(task.occurrence_slots)
        for day in days:
            for index, slot in enumerate(slots):
                key = occurrence_key(day, index)
                completion = completions.get((task.id, key))
                scheduled = _parse_slot(slot) if slot else task.due_time
                out.append(
                    Occurrence(
                        task_id=task.id,
                        occurrence_key=key,
                        occurrence_date=day,
                        slot_index=index,
                        scheduled_time=scheduled,
                        is_completed=completion is not None,
                        completed_at=completion.completed_at if completion else None,
                        title=task.title,
                        task_type=task.task_type,
                        priority=task.priority.value,
                        patient_friendly_text=task.patient_friendly_text,
                        description=task.description,
                        instruction_id=task.instruction_id,
                    )
                )

    out.sort(
        key=lambda o: (
            o.occurrence_date,
            o.scheduled_time or time(23, 59),
            o.task_id,
            o.slot_index,
        )
    )
    return out


def calendar_summary(
    db: Session, *, patient_id: int, start: date, end: date
) -> list[dict]:
    """Per-day counts for the mini calendar."""
    occurrences = expand_occurrences(db, patient_id=patient_id, start=start, end=end)
    buckets: dict[date, dict] = {}
    for occ in occurrences:
        bucket = buckets.setdefault(
            occ.occurrence_date,
            {
                "date": occ.occurrence_date,
                "total": 0,
                "completed": 0,
                "pending": 0,
                "types": set(),
            },
        )
        bucket["total"] += 1
        bucket["types"].add(occ.task_type.value)
        if occ.is_completed:
            bucket["completed"] += 1
        else:
            bucket["pending"] += 1

    return [
        {**b, "types": sorted(b["types"])}
        for b in sorted(buckets.values(), key=lambda x: x["date"])
    ]


def todays_checklist(db: Session, *, patient: Patient) -> dict:
    """Medication and care occurrences for the patient's own local date."""
    today = today_in_timezone(patient.timezone)
    checklist_types = [
        TaskType.MEDICATION,
        TaskType.WOUND_CARE,
        TaskType.REHABILITATION,
        TaskType.DIET,
        TaskType.ACTIVITY,
        TaskType.GENERAL_CARE,
    ]
    occurrences = expand_occurrences(
        db,
        patient_id=patient.id,
        start=today,
        end=today,
        task_types=checklist_types,
    )
    return {
        "date": today,
        "timezone": patient.timezone,
        "occurrences": occurrences,
        "completed": sum(1 for o in occurrences if o.is_completed),
        "total": len(occurrences),
        "note": (
            "Ticking an item is self-reported: it records that you did it. It is "
            "not medical verification and it does not change any instruction in "
            "your discharge summary."
        ),
    }


def plan_progress(db: Session, *, patient_id: int) -> dict:
    """Progress computed from database rows, never from UI state."""
    tasks = active_tasks_for_patient(db, patient_id=patient_id)
    total_tasks = len(tasks)
    if total_tasks == 0:
        return {
            "total_tasks": 0,
            "completed_tasks": 0,
            "percent": 0,
            "window_total_occurrences": 0,
            "window_completed_occurrences": 0,
        }

    one_off_done = sum(
        1 for t in tasks if t.recurrence == RecurrenceRule.NONE and t.status == TaskStatus.COMPLETED
    )

    today = date.today()
    window_start = today - timedelta(days=30)
    occurrences = expand_occurrences(
        db, patient_id=patient_id, start=window_start, end=today
    )
    window_total = len(occurrences)
    window_done = sum(1 for o in occurrences if o.is_completed)

    percent = int(round((window_done / window_total) * 100)) if window_total else (
        int(round((one_off_done / total_tasks) * 100))
    )

    return {
        "total_tasks": total_tasks,
        "completed_tasks": one_off_done,
        "percent": percent,
        "window_total_occurrences": window_total,
        "window_completed_occurrences": window_done,
    }


def get_task_for_patient(db: Session, *, task_id: int, patient_id: int) -> CareTask:
    task = db.get(CareTask, task_id)
    # Privacy-preserving: another patient's task reads as absent, not forbidden.
    if task is None or task.patient_id != patient_id:
        raise NotFoundError("Task not found.")
    if not task.is_active:
        raise NotFoundError("Task not found.")
    return task


def _validate_occurrence(task: CareTask, key: str) -> tuple[date, int, time | None]:
    """Confirm the occurrence genuinely belongs to this task's schedule."""
    try:
        day_str, slot_str = key.rsplit("_", 1)
        day = date.fromisoformat(day_str)
        slot_index = int(slot_str)
    except (ValueError, AttributeError):
        raise ValidationFailedError(
            "Occurrence key must look like YYYY-MM-DD_0.", details={"received": key}
        )

    slots = slots_for(task.occurrence_slots)
    if slot_index < 0 or slot_index >= len(slots):
        raise ValidationFailedError(
            "That dose slot does not exist for this task.",
            details={"slot_count": len(slots)},
        )

    valid_days = occurrence_dates(
        recurrence=task.recurrence,
        start=task.recurrence_start_date,
        end=task.recurrence_end_date,
        due_date=task.due_date,
        window_start=day,
        window_end=day,
    )
    if day not in valid_days:
        raise ValidationFailedError(
            "This task is not scheduled on that date.",
            details={"date": day.isoformat()},
        )

    return day, slot_index, _parse_slot(slots[slot_index])


def complete_occurrence(
    db: Session,
    *,
    task_id: int,
    occurrence_key_value: str,
    patient: Patient,
    user_id: int,
    note: str | None = None,
) -> tuple[CareTask, TaskCompletion]:
    """Record a self-reported completion. Idempotent and ownership-checked."""
    task = get_task_for_patient(db, task_id=task_id, patient_id=patient.id)
    day, slot_index, scheduled = _validate_occurrence(task, occurrence_key_value)

    today = today_in_timezone(patient.timezone)
    if day > today:
        raise ValidationFailedError(
            "You cannot tick off something that is scheduled for a future date.",
            details={"date": day.isoformat(), "today": today.isoformat()},
        )

    existing = db.execute(
        select(TaskCompletion).where(
            TaskCompletion.task_id == task.id,
            TaskCompletion.occurrence_key == occurrence_key_value,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(
            "This item is already marked as done.",
            details={"completed_at": existing.completed_at.isoformat()},
        )

    completion = TaskCompletion(
        task_id=task.id,
        patient_id=patient.id,
        occurrence_key=occurrence_key_value,
        occurrence_date=day,
        occurrence_slot=slot_index,
        scheduled_time=scheduled,
        completed_at=_utcnow(),
        completed_by_user_id=user_id,
        source="PATIENT_SELF_REPORT",
        note=(note or "")[:300] or None,
    )
    db.add(completion)

    try:
        db.flush()
    except IntegrityError:
        # Two concurrent requests raced; the constraint kept us honest.
        db.rollback()
        raise ConflictError("This item is already marked as done.")

    # A one-off task is finished once its single occurrence is ticked. A
    # recurring task stays PENDING; its progress lives in the completion rows.
    if task.recurrence == RecurrenceRule.NONE:
        task.status = TaskStatus.COMPLETED
        task.completed_at = completion.completed_at

    audit_service.record(
        db,
        action=AuditAction.TASK_COMPLETED,
        summary=f"Patient marked '{task.title}' as done for {day.isoformat()}.",
        actor_user_id=user_id,
        actor_role="PATIENT",
        patient_id=patient.id,
        object_type="care_task",
        object_id=task.id,
        meta={
            "occurrence_key": occurrence_key_value,
            "source": "PATIENT_SELF_REPORT",
        },
    )
    db.commit()
    db.refresh(task)
    return task, completion


def completion_history(
    db: Session, *, patient_id: int, limit: int = 100
) -> list[TaskCompletion]:
    return list(
        db.execute(
            select(TaskCompletion)
            .where(TaskCompletion.patient_id == patient_id)
            .order_by(TaskCompletion.completed_at.desc())
            .limit(min(limit, 500))
        ).scalars().all()
    )


def timeline_for_patient(db: Session, *, patient_id: int) -> list[dict]:
    """Dated plan items for the follow-up timeline view."""
    tasks = active_tasks_for_patient(db, patient_id=patient_id)
    entries: list[dict] = []
    for task in tasks:
        anchor = task.due_date or task.recurrence_start_date
        entries.append(
            {
                "task_id": task.id,
                "title": task.title,
                "task_type": task.task_type.value,
                "date": anchor,
                "recurrence": task.recurrence.value,
                "recurrence_end_date": task.recurrence_end_date,
                "status": task.status.value,
                "priority": task.priority.value,
                "has_date": anchor is not None,
                "patient_friendly_text": task.patient_friendly_text,
                "instruction_id": task.instruction_id,
            }
        )
    entries.sort(key=lambda e: (e["date"] is None, e["date"] or date.max, e["task_id"]))
    return entries
