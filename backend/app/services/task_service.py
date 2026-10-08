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
from backend.app.integrations.firebase import get_db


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
    def create_task(case_id: str, task_in: TaskCreate) -> Dict[str, Any]:
        """
        Create a new task in Firestore canonical subcollection 'cases/{caseId}/tasks/{taskId}'.
        Enforces human review safeguard for clinical items.
        """
        db = get_db()
        task_id = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()

        initial_status = (
            TaskStatus.PENDING_REVIEW.value
            if task_in.requires_human_review
            else TaskStatus.PENDING.value
        )

        task_data = {
            "id": task_id,
            "case_id": case_id,
            "title": task_in.title,
            "description": task_in.description,
            "category": task_in.category,
            "status": initial_status,
            "requires_human_review": task_in.requires_human_review,
            "is_clinical": task_in.is_clinical,
            "assigned_role": task_in.assigned_role or "coordinator",
            "due_date": task_in.due_date,
            "created_at": now_iso,
            "updated_at": now_iso,
        }

        # Write to cases/{caseId}/tasks/{taskId}
        db.collection("cases").document(case_id).collection("tasks").document(task_id).set(task_data)

        # Log execution event
        exec_event_id = str(uuid.uuid4())
        db.collection("cases").document(case_id).collection("execution").document(exec_event_id).set({
            "id": exec_event_id,
            "event_type": "task_created",
            "task_id": task_id,
            "title": task_in.title,
            "status": initial_status,
            "timestamp": now_iso,
        })

        return task_data

    @staticmethod
    def get_task_by_id(task_id: str, case_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Fetch task from Firestore, with fallback to in-memory store."""
        try:
            db = get_db()
            if case_id:
                doc = db.collection("cases").document(case_id).collection("tasks").document(task_id).get()
                if doc.exists:
                    return doc.to_dict()
                return None

            # Search across cases
            cases = db.collection("cases").stream()
            for c in cases:
                c_id = c.id
                doc = db.collection("cases").document(c_id).collection("tasks").document(task_id).get()
                if doc.exists:
                    return doc.to_dict()
        except Exception:
            pass

        # Fallback to in-memory/Member 1 store
        try:
            from app.store import get_store
            store_task = get_store().get(f"tasks/{task_id}")
            if store_task:
                return {
                    "id": store_task.get("task_id", task_id),
                    "case_id": store_task.get("case_id"),
                    "title": store_task.get("title"),
                    "description": store_task.get("description", store_task.get("original_text", "")),
                    "status": store_task.get("status"),
                    "due_date": store_task.get("due_date"),
                    **store_task,
                }
        except Exception:
            pass

        return None

    @staticmethod
    def list_tasks_by_case(case_id: str) -> List[Dict[str, Any]]:
        """List all tasks in 'cases/{caseId}/tasks' subcollection."""
        db = get_db()
        docs = db.collection("cases").document(case_id).collection("tasks").stream()
        tasks = [d.to_dict() for d in docs]
        tasks.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
        return tasks

    @staticmethod
    def update_task(task_id: str, task_update: TaskUpdate, case_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Update task in Firestore 'cases/{caseId}/tasks/{taskId}'."""
        db = get_db()
        current_task = TaskService.get_task_by_id(task_id, case_id=case_id)
        if not current_task:
            return None

        actual_case_id = current_task["case_id"]
        task_ref = db.collection("cases").document(actual_case_id).collection("tasks").document(task_id)

        update_data = task_update.model_dump(exclude_unset=True)
        for k, v in update_data.items():
            if hasattr(v, "value"):
                update_data[k] = v.value

        # Clinical safety guard: if task requires review and is pending review, prevent marking completed directly
        if "status" in update_data:
            next_status = update_data["status"]
            current_status = current_task["status"]
            if current_task.get("requires_human_review") and next_status in ("completed", "COMPLETED") and current_status in ("pending_review", "NEEDS_REVIEW"):
                raise ValueError("Clinical task requires human review approval before transitioning to completed.")

        now_iso = datetime.now(timezone.utc).isoformat()
        update_data["updated_at"] = now_iso
        task_ref.update(update_data)

        # Log execution state change
        exec_event_id = str(uuid.uuid4())
        db.collection("cases").document(actual_case_id).collection("execution").document(exec_event_id).set({
            "id": exec_event_id,
            "event_type": "task_updated",
            "task_id": task_id,
            "new_status": update_data.get("status", current_task["status"]),
            "timestamp": now_iso,
        })

        return task_ref.get().to_dict()
