from __future__ import annotations

from app.errors import Conflict, NotFound, Unprocessable
from app.schemas.voice import VoiceCallback
from app.services.audit_service import Actor, audit_op
from app.services.execution_service import event_op
from app.store import SERVER_TS, update_op


def process_callback(store, task_id: str, body: VoiceCallback, actor: Actor) -> tuple[dict, bool]:
    """Records a voice-call result. A callback NEVER changes task status or makes a clinical decision:
    it only updates voice state and appends ledger/audit entries. Returns (task, duplicate)."""
    path = f"tasks/{task_id}"
    task = store.get(path)
    if task is None:
        raise NotFound(f"Task {task_id} not found.")
    if task["status"] != "ACTIVE":
        raise Conflict(f"Voice callbacks only apply to ACTIVE tasks (task is {task['status']}).",
                       code="TASK_NOT_ACTIVE")
    v = task.get("voice") or {}
    if not v.get("enabled", True):
        raise Unprocessable("Voice follow-up is disabled for this task.", code="VOICE_DISABLED")
    if body.call_id in v.get("processed_call_ids", []):
        return task, True  # idempotent: webhook retries do not duplicate ledger entries

    outcome, case_id = body.outcome.value, task["case_id"]
    failed = body.status.value == "FAILED" or outcome == "CALL_FAILED"
    md = {"call_id": body.call_id, "outcome": outcome, "language": body.language, "call_status": body.status.value}
    if body.patient_response:
        md["patient_response"] = body.patient_response[:200]  # stored verbatim, never interpreted
    voice = {**v, "last_call_status": body.status.value, "last_call_at": body.timestamp or SERVER_TS,
             "last_outcome": outcome, "last_call_id": body.call_id, "attempts": int(v.get("attempts", 0)) + 1,
             "processed_call_ids": [*v.get("processed_call_ids", []), body.call_id][-50:]}

    ops = [update_op(path, {"voice": voice, "updated_at": SERVER_TS}),
           event_op(case_id, task_id, "VOICE_CALL_FAILED" if failed else "VOICE_CALL_COMPLETED", actor,
                    "ACTIVE", "ACTIVE", md)]
    if outcome == "CONFIRMED":
        ops.append(event_op(case_id, task_id, "PATIENT_CONFIRMED", actor, "ACTIVE", "ACTIVE", md))
    elif outcome == "DECLINED":
        ops.append(event_op(case_id, task_id, "PATIENT_DECLINED", actor, "ACTIVE", "ACTIVE", md))
    ops.append(audit_op(actor, "VOICE_CALLBACK_RECEIVED", "TASK", task_id, case_id, "ACTIVE", "ACTIVE",
                        {"call_id": body.call_id, "outcome": outcome}))
    store.apply(ops, expect=[(path, "status", "ACTIVE")])
    return store.get(path), False
