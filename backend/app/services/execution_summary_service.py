from typing import Optional, Dict, Any, List
from backend.app.integrations.firebase import get_db
from backend.app.schemas.execution_summary import ExecutionSummaryRead


class ExecutionSummaryService:
    @staticmethod
    def get_summary_by_case(case_id: str) -> Optional[Dict[str, Any]]:
        """
        Aggregate execution summary directly from canonical Firestore:
        - cases/{caseId}
        - cases/{caseId}/tasks
        - cases/{caseId}/reviews
        - cases/{caseId}/execution
        """
        db = get_db()
        case_doc = db.collection("cases").document(case_id).get()
        if not case_doc.exists:
            return None

        case_data = case_doc.to_dict()

        # Fetch subcollections
        task_docs = [t.to_dict() for t in db.collection("cases").document(case_id).collection("tasks").stream()]
        review_docs = [r.to_dict() for r in db.collection("cases").document(case_id).collection("reviews").stream()]
        exec_docs = [e.to_dict() for e in db.collection("cases").document(case_id).collection("execution").stream()]

        # Sort execution events chronologically
        exec_docs.sort(key=lambda x: str(x.get("timestamp", "")))

        # Compute task metrics
        total_tasks = len(task_docs)
        pending = sum(1 for t in task_docs if t.get("status") == "pending")
        completed = sum(1 for t in task_docs if t.get("status") == "completed")
        needs_review = sum(1 for t in task_docs if t.get("status") == "pending_review")

        # Categorize appointment history
        appointment_history = [
            t for t in task_docs if t.get("category") == "appointment"
        ]

        # Extract reminder and call outcomes
        reminder_call_outcomes = [
            e for e in exec_docs if e.get("event_type") in ("voice_callback", "reminder_sent", "call_completed")
        ]

        # Extract reviewer resolutions
        reviewer_resolutions = [
            r for r in review_docs if r.get("status") in ("approved", "rejected", "modified") or r.get("resolved_at")
        ]

        return {
            "case_id": case_id,
            "patient_id": case_data.get("patient_id", "unknown"),
            "discharge_date": case_data.get("discharge_date"),
            "total_tasks": total_tasks,
            "pending": pending,
            "completed": completed,
            "needs_review": needs_review,
            "appointment_history": appointment_history,
            "reminder_call_outcomes": reminder_call_outcomes,
            "reviewer_resolutions": reviewer_resolutions,
            "chronological_execution_history": exec_docs,
            "metadata": {
                "status": case_data.get("status"),
                "synthetic_mrn": case_data.get("synthetic_mrn"),
            }
        }
