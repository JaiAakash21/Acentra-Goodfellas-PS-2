from __future__ import annotations

from app.errors import Conflict, Forbidden, NotFound, Unprocessable
from app.schemas.review import Review, ReviewResolve
from app.services import authorization_service as authz
from app.services.audit_service import Actor, audit_op
from app.services.execution_service import event_op
from app.services.gates import REASONS, integrity_check, introduces_new_facts
from app.services.task_service import transition_task
from app.store import SERVER_TS, Op, create_op, update_op
from app.utils.common import new_id

OPEN = ("PENDING", "ESCALATED")


def interpretation_for(title: str, codes: list[str]) -> str:
    """Templated restatement ONLY - states what is unclear, never guesses the missing value."""
    gaps = "; ".join(REASONS.get(c, c) for c in codes)
    return f"Source appears to describe: '{title}'. Needs clinician-side clarification: {gaps}"


def build_review(case_id: str, task_id: str, instruction_id: str, title: str, original_text: str,
                 source: dict, codes: list[str], confidence: float | None) -> tuple[Op, str, str]:
    review_id = new_id("REV")
    reason = REASONS.get(codes[0], codes[0]) if codes else "Needs review."
    doc = Review(review_id=review_id, case_id=case_id, task_id=task_id, instruction_id=instruction_id,
                 reason=reason, reason_codes=codes, original_text=original_text, source=source,
                 ai_interpretation=interpretation_for(title, codes), confidence=confidence).model_dump(mode="json")
    doc.update({"title": title, "created_at": SERVER_TS, "resolved_at": None, "updated_at": SERVER_TS})
    return create_op(f"reviews/{review_id}", doc), review_id, reason


def reopen_review_op(task: dict, actor: Actor, notes: str) -> tuple[Op, str]:
    ev = task["evidence"]
    op, rid, _ = build_review(task["case_id"], task["task_id"], task["instruction_id"], task["title"],
                              task["original_text"], {k: ev.get(k) for k in ("page", "section", "line_start", "line_end")}
                              | {"text": ev["source_text"]}, ["REOPENED_BY_CARE_TEAM"], None)
    op.data["reason"] = f"Re-opened by care team: {notes[:200]}"
    return op, rid


def list_reviews(store, user: dict, status: str | None = None) -> list[dict]:
    authz.require_roles(user, "REVIEWER", "ADMIN")
    revs = store.list("reviews", {"status": status} if status else None)
    if not status:
        revs = [r for r in revs if r["status"] in OPEN]
    revs.sort(key=lambda r: (str(r.get("created_at")), r["review_id"]))
    return revs


def get_review(store, user: dict, review_id: str) -> dict:
    authz.require_roles(user, "REVIEWER", "ADMIN")
    r = store.get(f"reviews/{review_id}")
    if r is None:
        raise NotFound(f"Review {review_id} not found.")
    task = store.get(f"tasks/{r['task_id']}") if r.get("task_id") else None
    return {**r, "task": task and {k: task[k] for k in ("task_id", "title", "status", "type", "evidence")}}


def resolve_review(store, user: dict, review_id: str, body: ReviewResolve) -> dict:
    authz.require_roles(user, "REVIEWER", "ADMIN")
    path = f"reviews/{review_id}"
    review = store.get(path)
    if review is None:
        raise NotFound(f"Review {review_id} not found.")
    if review["status"] not in OPEN:
        raise Conflict(f"Review already resolved ({review['status']}).", code="REVIEW_ALREADY_RESOLVED")
    if body.reviewer_id and body.reviewer_id != user["user_id"]:
        raise Forbidden("reviewer_id must match the authenticated reviewer.")
    task = store.get(f"tasks/{review['task_id']}")
    if task is None:
        raise NotFound("Task for this review no longer exists.")

    actor = Actor(user["user_id"], user["role"])
    action = body.action.value
    notes = (body.notes or "")[:300]
    md = {"review_id": review_id, "action": action, "notes": notes, "reason": review["reason"]}
    rv: dict = {"reviewer_id": user["user_id"], "updated_at": SERVER_TS,
                "resolution": {"action": action, "notes": notes, "edited_fields": body.edited_fields}}
    updates: dict = {"review_id": review_id}

    if action in ("APPROVE", "EDIT"):
        updates.update(safety_status="HUMAN_APPROVED", reviewed_by=user["user_id"])
        if action == "EDIT":
            for k, v in body.edited_fields.items():
                if introduces_new_facts(task["original_text"], v):
                    raise Unprocessable(f"Edit to '{k}' introduces numbers/doses/durations that are not in the "
                                        "source instruction. Reviewers cannot add clinical information.",
                                        code="UNSUPPORTED_CLINICAL_INFO")
            edited = dict(body.edited_fields)
            if "patient_friendly_text" in edited:
                res = integrity_check(task["original_text"], edited["patient_friendly_text"])
                if not res.passed:
                    raise Unprocessable("Edited text changes critical information: " + "; ".join(res.mismatches),
                                        code="INTEGRITY_FAILED")
                edited.setdefault("description", edited["patient_friendly_text"])
            updates.update(edited)
            updates["integrity_status"] = "PASS"
        elif task.get("integrity_status") == "INTEGRITY_FAILED":
            # Safe fallback: show the clinician's own wording, never the failed rewrite.
            updates.update(patient_friendly_text=task["original_text"], description=task["original_text"],
                           integrity_status="PASS")
            md["integrity_fallback"] = "original_text"
        rv.update(status="EDITED" if action == "EDIT" else "APPROVED", resolved_at=SERVER_TS)
        path_ = ["APPROVED", "ACTIVE"]
    elif action == "REJECT":
        rv.update(status="REJECTED", resolved_at=SERVER_TS)
        path_ = ["REJECTED"]
    else:  # ESCALATE
        rv.update(status="ESCALATED", resolved_at=None)
        path_ = ["ESCALATED"]

    extra = [update_op(path, rv),
             event_op(task["case_id"], task["task_id"], "TASK_REVIEWED", actor, task["status"], task["status"], md),
             audit_op(actor, "REVIEW_RESOLVED", "REVIEW", review_id, task["case_id"], review["status"],
                      rv["status"], md)]
    transition_task(store, task["task_id"], path_, actor, metadata=md, updates=updates,
                    extra_ops=extra, extra_expect=[(path, "status", review["status"])])
    return store.get(path)
