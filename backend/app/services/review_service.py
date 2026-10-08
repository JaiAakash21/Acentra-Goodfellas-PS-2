from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from app.errors import Conflict, Forbidden, NotFound, Unprocessable
from app.schemas.review import Review, ReviewResolve, ReviewCreate, ReviewResolution, ReviewStatus
from app.services import authorization_service as authz
from app.services.audit_service import Actor, audit_op
from app.services.execution_service import event_op
from app.services.gates import REASONS, integrity_check, introduces_new_facts
from app.services.task_service import transition_task
from app.store import SERVER_TS, Op, create_op, update_op
from app.utils.common import new_id
from backend.app.integrations.firebase import get_db
from backend.app.security.auth import CurrentUser
from backend.app.security.audit_context import record_audit_event

OPEN = ("PENDING", "ESCALATED")


# Member 1 functions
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
    action = body.action.value if hasattr(body.action, "value") else str(body.action)
    notes = (body.notes or "")[:300]
    md = {"review_id": review_id, "action": action, "notes": notes, "reason": review["reason"]}
    rv: dict = {"reviewer_id": user["user_id"], "updated_at": SERVER_TS,
                "resolution": {"action": action, "notes": notes, "edited_fields": body.edited_fields}}
    updates: dict = {"review_id": review_id}

    if action in ("APPROVE", "EDIT"):
        updates.update(safety_status="HUMAN_APPROVED", reviewed_by=user["user_id"])
        if action == "EDIT":
            for k, v in (body.edited_fields or {}).items():
                if introduces_new_facts(task["original_text"], v):
                    raise Unprocessable(f"Edit to '{k}' introduces numbers/doses/durations that are not in the "
                                        "source instruction. Reviewers cannot add clinical information.",
                                        code="UNSUPPORTED_CLINICAL_INFO")
            edited = dict(body.edited_fields or {})
            if "patient_friendly_text" in edited:
                res = integrity_check(task["original_text"], edited["patient_friendly_text"])
                if not res.passed:
                    raise Unprocessable("Edited text changes critical information: " + "; ".join(res.mismatches),
                                        code="INTEGRITY_FAILED")
                edited.setdefault("description", edited["patient_friendly_text"])
            updates.update(edited)
            updates["integrity_status"] = "PASS"
        elif task.get("integrity_status") == "INTEGRITY_FAILED":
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


# Member 4 Class Service
class ReviewService:
    @staticmethod
    def create_review(case_id: str, review_in: ReviewCreate) -> Dict[str, Any]:
        """Create a clinical review item in 'cases/{caseId}/reviews/{reviewId}'."""
        db = get_db()
        review_id = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()

        review_data = {
            "id": review_id,
            "case_id": case_id,
            "task_id": review_in.task_id,
            "reviewer_id": review_in.reviewer_id or "pending_assignment",
            "reviewer_role": review_in.reviewer_role or "REVIEWER",
            "status": ReviewStatus.PENDING.value,
            "clinical_rationale": review_in.clinical_rationale,
            "reviewer_notes": review_in.reviewer_notes,
            "created_at": now_iso,
            "updated_at": now_iso,
            "resolved_at": None,
        }

        db.collection("cases").document(case_id).collection("reviews").document(review_id).set(review_data)

        # Log execution event
        exec_event_id = str(uuid.uuid4())
        db.collection("cases").document(case_id).collection("execution").document(exec_event_id).set({
            "id": exec_event_id,
            "event_type": "review_requested",
            "review_id": review_id,
            "task_id": review_in.task_id,
            "timestamp": now_iso,
        })

        return review_data

    @staticmethod
    def get_review_by_id(review_id: str, case_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Fetch review document from Firestore."""
        db = get_db()
        if case_id:
            doc = db.collection("cases").document(case_id).collection("reviews").document(review_id).get()
            if doc.exists:
                return doc.to_dict()
            return None

        # Search across cases
        cases = db.collection("cases").stream()
        for c in cases:
            doc = db.collection("cases").document(c.id).collection("reviews").document(review_id).get()
            if doc.exists:
                return doc.to_dict()
        return None

    @staticmethod
    def list_reviews(case_id: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """List reviews from Firestore across all cases or for a specific case."""
        db = get_db()
        reviews = []
        if case_id:
            case_docs = [db.collection("cases").document(case_id).get()]
        else:
            case_docs = list(db.collection("cases").stream())

        for c in case_docs:
            if not c.exists:
                continue
            r_stream = db.collection("cases").document(c.id).collection("reviews").stream()
            for r in r_stream:
                r_data = r.to_dict()
                if status is None or r_data.get("status") == status:
                    reviews.append(r_data)

        reviews.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
        return reviews

    @staticmethod
    def resolve_review(
        review_id: str,
        resolution: ReviewResolution,
        reviewer_user: CurrentUser,
        case_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Resolve a review item in Firestore."""
        db = get_db()
        current_review = ReviewService.get_review_by_id(review_id, case_id=case_id)
        if not current_review:
            return None

        actual_case_id = current_review["case_id"]
        review_ref = db.collection("cases").document(actual_case_id).collection("reviews").document(review_id)

        now_iso = datetime.now(timezone.utc).isoformat()
        decision_val = resolution.decision.value

        update_payload = {
            "status": decision_val,
            "reviewer_id": reviewer_user.user_id,
            "reviewer_role": reviewer_user.role.value,
            "resolved_at": now_iso,
            "updated_at": now_iso,
            "reviewer_notes": resolution.reviewer_notes,
            "clinical_rationale": resolution.clinical_rationale,
            "modification_instructions": resolution.modification_instructions,
        }
        review_ref.update(update_payload)

        # Update associated task if linked
        task_id = current_review.get("task_id")
        previous_task_status = None
        new_task_status = None

        if task_id:
            task_ref = db.collection("cases").document(actual_case_id).collection("tasks").document(task_id)
            task_doc = task_ref.get()
            if task_doc.exists:
                t_data = task_doc.to_dict()
                previous_task_status = t_data.get("status")

                if resolution.decision in (ReviewStatus.APPROVED, "approved"):
                    new_task_status = "in_progress"
                elif resolution.decision in (ReviewStatus.REJECTED, "rejected"):
                    new_task_status = "cancelled"
                elif resolution.decision in (ReviewStatus.MODIFIED, "modified"):
                    new_task_status = "pending_review"

                task_ref.update({
                    "status": new_task_status,
                    "updated_at": now_iso,
                    "last_review_decision": decision_val,
                })

        record_audit_event(
            actor=reviewer_user.user_id,
            role=reviewer_user.role.value,
            event="review:resolved",
            entity="review",
            entity_id=review_id,
            case_id=actual_case_id,
            previous_state={"status": current_review["status"], "task_status": previous_task_status},
            new_state={"status": decision_val, "task_status": new_task_status},
            metadata={
                "task_id": task_id,
                "notes": resolution.reviewer_notes,
                "rationale": resolution.clinical_rationale,
            }
        )

        exec_event_id = str(uuid.uuid4())
        db.collection("cases").document(actual_case_id).collection("execution").document(exec_event_id).set({
            "id": exec_event_id,
            "event_type": "review_resolved",
            "review_id": review_id,
            "decision": decision_val,
            "reviewer_id": reviewer_user.user_id,
            "timestamp": now_iso,
        })

        return review_ref.get().to_dict()
