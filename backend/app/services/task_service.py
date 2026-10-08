import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from backend.app.integrations.firebase import get_db
from backend.app.schemas.task import TaskCreate, TaskUpdate, TaskStatus
from backend.app.orchestration.state_machine import TaskStateMachine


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

        # Also write an execution event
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
        """
        Fetch task from Firestore. If case_id is known, retrieves directly;
        otherwise searches across cases.
        """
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

        # Validate status transition if status is being updated
        if "status" in update_data:
            current_status = TaskStatus(current_task["status"])
            next_status = TaskStatus(update_data["status"])
            # Clinical safety guard: if task requires review and is not approved, prevent marking completed directly
            if current_task.get("requires_human_review") and next_status == TaskStatus.COMPLETED and current_status == TaskStatus.PENDING_REVIEW:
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
