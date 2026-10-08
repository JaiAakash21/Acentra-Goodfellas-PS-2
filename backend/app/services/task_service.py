from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from app.errors import Forbidden, InvalidTransition, NotFound, Unprocessable
from app.orchestration.transitions import PATIENT_VISIBLE, validate_transition
from app.schemas.task import TaskPatch, TaskCreate, TaskUpdate, TaskStatus
from app.services import authorization_service as authz
from app.services.audit_service import Actor, audit_op
from app.services.case_state import compute_case_fields
from app.services.execution_service import STATUS_EVENT, event_op
from app.services.gates import translation_check
from app.store import SERVER_TS, Op, update_op
from backend.app.db.session import SessionLocal
from backend.app.models.case import Case as CaseRecord
from backend.app.models.task import Task as TaskRecord


# Member 1 functions
def get_task_for(store, user: dict, task_id: str) -> dict:
    task = store.get(f"tasks/{task_id}")
    if task is None:
        raise NotFound(f"Task {task_id} not found.")
    case = authz.get_case_for(store, user, task["case_id"])
    if user["role"] == "PATIENT" and task["status"] not in PATIENT_VISIBLE:
        raise NotFound(f"Task {task_id} not found.")  # unreviewed items are invisible to patients
    return task


def list_tasks(store, user: dict, case_id: str) -> list[dict]:
    authz.get_case_for(store, user, case_id)
    tasks = store.list("tasks", {"case_id": case_id})
    if user["role"] == "PATIENT":
        tasks = [t for t in tasks if t["status"] in PATIENT_VISIBLE]
    tasks.sort(key=lambda t: (t.get("created_at") is None, str(t.get("created_at")), t["task_id"]))
    return [authz.task_view(user, t) for t in tasks]


def transition_task(store, task_id: str, path: list[str], actor: Actor, *, metadata: dict | None = None,
                    updates: dict | None = None, extra_ops: list[Op] | None = None,
                    extra_expect: list | None = None) -> dict:
    """Move a task along `path` (e.g. ['VALIDATING','APPROVED','ACTIVE']).

    Every hop is validated against ALLOWED_TRANSITIONS and emits its own execution event + audit
    entry. Task, case counters, ledger and audit commit in ONE atomic write, guarded by an
    expected-current-status precondition (blocks concurrent conflicting updates).
    """
    task_path = f"tasks/{task_id}"
    task = store.get(task_path)
    if task is None:
        raise NotFound(f"Task {task_id} not found.")
    start = cur = task["status"]
    case_id = task["case_id"]
    integrity = (updates or {}).get("integrity_status", task.get("integrity_status"))
    ops: list[Op] = []
    for to in path:
        validate_transition(cur, to)
        if to == "ACTIVE" and integrity == "INTEGRITY_FAILED":
            raise Unprocessable("Task cannot be activated: patient-friendly text failed the integrity check.",
                                code="INTEGRITY_FAILED")
        md = dict(metadata or {})
        ops.append(event_op(case_id, task_id, STATUS_EVENT[to], actor, cur, to, md))
        ops.append(audit_op(actor, STATUS_EVENT[to], "TASK", task_id, case_id, cur, to, md))
        cur = to

    upd = {"status": cur, "updated_at": SERVER_TS, **(updates or {})}
    if cur == "COMPLETED":
        upd["completed_at"] = SERVER_TS
        upd["completed_by"] = actor.actor_id
    ops.insert(0, update_op(task_path, upd))

    tasks = store.list("tasks", {"case_id": case_id})
    for t in tasks:
        if t["task_id"] == task_id:
            t["status"] = cur
    case = store.get(f"cases/{case_id}") or {}
    ops.append(update_op(f"cases/{case_id}", compute_case_fields(tasks, case.get("blocked_instruction_count", 0))))
    ops.extend(extra_ops or [])
    store.apply(ops, expect=[(task_path, "status", start), *(extra_expect or [])])
    return store.get(task_path)


def patch_task(store, user: dict, task_id: str, body: TaskPatch) -> dict:
    task = get_task_for(store, user, task_id)
    role = user["role"]
    staff_edit = role in ("COORDINATOR", "ADMIN")
    actor = Actor(user["user_id"], role)
    if body.model_dump(exclude_none=True) == {}:
        raise Unprocessable("Nothing to update.", code="EMPTY_PATCH")

    updates: dict = {}
    if body.priority is not None:
        if not staff_edit:
            raise Forbidden("Only coordinators can change priority.")
        updates["priority"] = body.priority.value
    if body.translated_text is not None:
        if not staff_edit:
            raise Forbidden("Only coordinators can set translations.")
        res = translation_check(task["original_text"], body.translated_text)
        if not res.passed:
            raise Unprocessable("Translation changes critical numbers: "
                                + "; ".join(res.mismatches), code="INTEGRITY_FAILED")
        updates["translated_text"] = body.translated_text

    if body.status is None:
        store.apply([update_op(f"tasks/{task_id}", {**updates, "updated_at": SERVER_TS}),
                     audit_op(actor, "TASK_UPDATED", "TASK", task_id, task["case_id"],
                              metadata={"fields": sorted(updates)})],
                    expect=[(f"tasks/{task_id}", "status", task["status"])])
        return authz.task_view(user, store.get(f"tasks/{task_id}"))

    target = body.status.value if hasattr(body.status, "value") else str(body.status)
    if target == "COMPLETED":
        authz.require_roles(user, "PATIENT", "COORDINATOR", "ADMIN")
        md = {"completed_by_role": role}
        if body.notes:
            md["notes"] = body.notes[:300]
        out = transition_task(store, task_id, ["COMPLETED"], actor, metadata=md, updates=updates)
    elif target == "NEEDS_REVIEW":
        authz.require_roles(user, "COORDINATOR", "ADMIN")
        if not body.notes:
            raise Unprocessable("notes are required when re-opening a task for review.", code="NOTES_REQUIRED")
        from app.services.review_service import reopen_review_op
        review_op, review_id = reopen_review_op(task, actor, body.notes)
        out = transition_task(store, task_id, ["NEEDS_REVIEW"], actor,
                              metadata={"reason": "Re-opened by care team", "review_id": review_id},
                              updates={**updates, "review_id": review_id}, extra_ops=[review_op])
    else:
        raise InvalidTransition(f"Status {target} can only be set by the system or through the review workflow.")
    return authz.task_view(user, out)


# Member 4 Class Service
class TaskService:
    @staticmethod
    def _to_dict(db, task: TaskRecord) -> Dict[str, Any]:
        case = db.get(CaseRecord, task.case_id)
        return {
            **(task.details or {}),
            "id": task.id,
            "case_id": task.case_id,
            "patient_id": case.patient_id if case else None,
            "title": task.title,
            "description": task.description,
            "category": task.category,
            "type": (task.details or {}).get("type", task.category),
            "status": task.status,
            "requires_human_review": task.requires_human_review,
            "is_clinical": task.is_clinical,
            "assigned_role": task.assigned_role,
            "due_date": task.due_date,
            "created_at": task.created_at,
            "updated_at": task.updated_at,
        }

    @staticmethod
    def replace_case_tasks(case_id: str, tasks: list[dict]) -> list[dict]:
        with SessionLocal() as db:
            if not db.get(CaseRecord, case_id):
                raise ValueError("Discharge case not found")
            db.query(TaskRecord).filter(TaskRecord.case_id == case_id).delete(synchronize_session=False)
            records = []
            for data in tasks:
                details = dict(data)
                record = TaskRecord(
                    id=data["id"],
                    case_id=case_id,
                    title=data["title"],
                    description=data.get("description"),
                    category=data.get("category", "general"),
                    status=str(data.get("status", "pending")).lower(),
                    requires_human_review=True,
                    is_clinical=True,
                    assigned_role="patient",
                    due_date=data.get("due_date"),
                    details=details,
                )
                db.add(record)
                records.append(record)
            db.commit()
            for record in records:
                db.refresh(record)
            return [TaskService._to_dict(db, record) for record in records]

    @staticmethod
    def list_all_tasks(patient_id: Optional[str] = None, case_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with SessionLocal() as db:
            query = db.query(TaskRecord).join(CaseRecord, TaskRecord.case_id == CaseRecord.id)
            if patient_id:
                query = query.filter(CaseRecord.patient_id == patient_id)
            if case_id:
                query = query.filter(TaskRecord.case_id == case_id)
            records = query.order_by(TaskRecord.created_at.desc()).all()
            return [TaskService._to_dict(db, record) for record in records]

    @staticmethod
    def create_task(case_id: str, task_in: TaskCreate) -> Dict[str, Any]:
        with SessionLocal() as db:
            if not db.get(CaseRecord, case_id):
                raise ValueError("Discharge case not found")
            values = task_in.model_dump(exclude={"case_id"})
            details = dict(values)
            record = TaskRecord(
                id=str(uuid.uuid4()),
                case_id=case_id,
                title=task_in.title,
                description=task_in.description,
                category=task_in.category,
                status=(TaskStatus.PENDING_REVIEW.value if task_in.requires_human_review else TaskStatus.PENDING.value),
                requires_human_review=task_in.requires_human_review,
                is_clinical=task_in.is_clinical,
                assigned_role=task_in.assigned_role or "coordinator",
                due_date=task_in.due_date,
                details=details,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return TaskService._to_dict(db, record)

    @staticmethod
    def get_task_by_id(task_id: str, case_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with SessionLocal() as db:
            record = db.get(TaskRecord, task_id)
            if not record or (case_id and record.case_id != case_id):
                return None
            return TaskService._to_dict(db, record)

    @staticmethod
    def list_tasks_by_case(case_id: str) -> List[Dict[str, Any]]:
        return TaskService.list_all_tasks(case_id=case_id)

    @staticmethod
    def update_task(task_id: str, task_update: TaskUpdate, case_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with SessionLocal() as db:
            record = db.get(TaskRecord, task_id)
            if not record or (case_id and record.case_id != case_id):
                return None
            updates = task_update.model_dump(exclude_unset=True)
            next_status = updates.get("status")
            if hasattr(next_status, "value"):
                next_status = next_status.value
            if next_status and record.requires_human_review and next_status.lower() == "completed" and record.status.lower() in ("pending_review", "needs_review"):
                raise ValueError("Clinical task requires human review approval before transitioning to completed.")
            for key, value in updates.items():
                if hasattr(value, "value"):
                    value = value.value
                if hasattr(record, key):
                    setattr(record, key, value.lower() if key == "status" and isinstance(value, str) else value)
                else:
                    record.details = {**(record.details or {}), key: value}
            db.commit()
            db.refresh(record)
            return TaskService._to_dict(db, record)
