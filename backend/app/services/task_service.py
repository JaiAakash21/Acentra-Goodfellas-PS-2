from __future__ import annotations

from app.errors import Forbidden, InvalidTransition, NotFound, Unprocessable
from app.orchestration.transitions import PATIENT_VISIBLE, validate_transition
from app.schemas.task import TaskPatch
from app.services import authorization_service as authz
from app.services.audit_service import Actor, audit_op
from app.services.case_state import compute_case_fields
from app.services.execution_service import STATUS_EVENT, event_op
from app.services.gates import translation_check
from app.store import SERVER_TS, Op, update_op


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

    target = body.status.value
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
