"""Append-only execution ledger + doctor-facing summary (derived ONLY from recorded events)."""
from __future__ import annotations

from app.schemas.execution import ExecutionEvent
from app.services.audit_service import Actor
from app.store import SERVER_TS, Op, create_op
from app.utils.common import new_id, next_sequence

STATUS_EVENT = {
    "VALIDATING": "TASK_VALIDATED", "NEEDS_REVIEW": "TASK_NEEDS_REVIEW", "APPROVED": "TASK_APPROVED",
    "ACTIVE": "TASK_ACTIVATED", "COMPLETED": "TASK_COMPLETED", "REJECTED": "TASK_REJECTED",
    "ESCALATED": "TASK_ESCALATED",
}
STATUS_EVENTS = set(STATUS_EVENT.values())

DISCLAIMER = ("Execution summary of recorded workflow events only. It contains no diagnosis, "
              "clinical assessment, or treatment recommendation.")


def event_op(case_id: str, task_id: str | None, event_type: str, actor: Actor,
             from_status: str | None = None, to_status: str | None = None,
             metadata: dict | None = None) -> Op:
    event_id = new_id("EXEC")
    ev = ExecutionEvent(event_id=event_id, case_id=case_id, task_id=task_id, event_type=event_type,
                        actor=actor.role, actor_id=actor.actor_id, from_status=from_status,
                        to_status=to_status, metadata=metadata or {},
                        sequence=next_sequence()).model_dump(mode="json")
    ev["timestamp"] = SERVER_TS
    return create_op(f"cases/{case_id}/execution_events/{event_id}", ev)


def list_events(store, case_id: str) -> list[dict]:
    return sorted(store.list(f"cases/{case_id}/execution_events"), key=lambda e: e["sequence"])


def build_summary(store, case_id: str) -> dict:
    tasks: dict[str, dict] = {}
    voice: list[dict] = []
    for e in list_events(store, case_id):
        tid, et, md = e.get("task_id"), e["event_type"], e.get("metadata") or {}
        if et == "TASK_CREATED" and tid:
            tasks[tid] = {"task_id": tid, "task": md.get("title"), "type": md.get("type"), "status": "INGEST",
                          "completed_at": None, "reason": None}
        elif et in STATUS_EVENTS and tid in tasks:
            tasks[tid]["status"] = e["to_status"]
            if e["to_status"] == "COMPLETED":
                tasks[tid]["completed_at"] = e.get("timestamp")
            if e["to_status"] in ("NEEDS_REVIEW", "ESCALATED"):
                tasks[tid]["reason"] = md.get("reason")
        elif et in ("VOICE_CALL_COMPLETED", "VOICE_CALL_FAILED"):
            voice.append({"task_id": tid, "call_id": md.get("call_id"), "outcome": md.get("outcome"),
                          "language": md.get("language"), "at": e.get("timestamp")})
    vals = list(tasks.values())
    count = lambda *s: sum(1 for t in vals if t["status"] in s)  # noqa: E731
    return {
        "case_id": case_id,
        "summary": {
            "total_tasks": len(vals),
            "completed": count("COMPLETED"),
            "pending": count("INGEST", "VALIDATING", "APPROVED", "ACTIVE"),
            "needs_review": count("NEEDS_REVIEW", "ESCALATED"),
            "rejected": count("REJECTED"),
        },
        "completed_actions": [{"task_id": t["task_id"], "task": t["task"], "completed_at": t["completed_at"]}
                              for t in vals if t["status"] == "COMPLETED"],
        "pending_actions": [{"task_id": t["task_id"], "task": t["task"], "status": t["status"]}
                            for t in vals if t["status"] in ("INGEST", "VALIDATING", "APPROVED", "ACTIVE")],
        "voice_interactions": voice,
        "review_items": [{"task_id": t["task_id"], "task": t["task"], "status": t["status"], "reason": t["reason"]}
                         for t in vals if t["status"] in ("NEEDS_REVIEW", "ESCALATED")],
        "disclaimer": DISCLAIMER,
    }
