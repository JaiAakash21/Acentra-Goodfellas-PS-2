import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from backend.app.integrations.firebase import get_db
from backend.app.schemas.review import ReviewCreate, ReviewResolution, ReviewStatus
from backend.app.security.auth import CurrentUser
from backend.app.security.audit_context import record_audit_event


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
        """
        Resolve a review item:
        - update review in Firestore
        - update associated task through workflow
        - append audit event and execution event
        """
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

                if resolution.decision == ReviewStatus.APPROVED:
                    new_task_status = "in_progress"
                elif resolution.decision == ReviewStatus.REJECTED:
                    new_task_status = "cancelled"
                elif resolution.decision == ReviewStatus.MODIFIED:
                    new_task_status = "pending_review"

                task_ref.update({
                    "status": new_task_status,
                    "updated_at": now_iso,
                    "last_review_decision": decision_val,
                })

        # Append-only audit event in Firestore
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

        # Append-only execution history event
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
