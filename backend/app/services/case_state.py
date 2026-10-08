"""Derives a case's counters + workflow_state from its tasks (single source of truth = tasks)."""
from __future__ import annotations

from app.store import SERVER_TS


def compute_case_fields(tasks: list[dict], blocked: int = 0) -> dict:
    st = [t["status"] for t in tasks]
    n = lambda *s: sum(1 for x in st if x in s)  # noqa: E731
    if not tasks:
        wf = "INGEST"
    elif n("NEEDS_REVIEW", "ESCALATED"):
        wf = "NEEDS_REVIEW"
    elif all(x in ("COMPLETED", "REJECTED") for x in st) and n("COMPLETED"):
        wf = "COMPLETED"
    elif n("ACTIVE"):
        wf = "ACTIVE"
    elif n("APPROVED"):
        wf = "APPROVED"
    elif n("VALIDATING", "INGEST"):
        wf = "VALIDATING"
    else:
        wf = "COMPLETED"
    return {
        "workflow_state": wf, "status": wf,
        "task_count": len(tasks),
        "pending_task_count": n("ACTIVE", "APPROVED"),
        "completed_task_count": n("COMPLETED"),
        "review_task_count": n("NEEDS_REVIEW", "ESCALATED"),
        "rejected_task_count": n("REJECTED"),
        "updated_at": SERVER_TS,
    }
