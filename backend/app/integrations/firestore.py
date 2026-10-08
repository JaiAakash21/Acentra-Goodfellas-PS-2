"""
Firestore Canonical Client & Realtime Update Helper.
Firebase Firestore is the CANONICAL operational database / single source of truth.
"""
from typing import Dict, Any, Optional
import logging
from backend.app.integrations.firebase import get_db

logger = logging.getLogger(__name__)


class FirestoreProjectionService:
    """Helper for writing state changes to Firestore collections for realtime listeners."""

    def __init__(self):
        pass

    @property
    def db(self):
        return get_db()

    def project_case_update(self, case_id: str, case_data: Dict[str, Any]) -> bool:
        try:
            self.db.collection("cases").document(case_id).set(case_data, merge=True)
            return True
        except Exception as e:
            logger.error(f"[Firestore] Failed writing case {case_id}: {e}")
            return False

    def project_task_update(self, case_id: str, task_id: str, task_data: Dict[str, Any]) -> bool:
        try:
            self.db.collection("cases").document(case_id).collection("tasks").document(task_id).set(task_data, merge=True)
            return True
        except Exception as e:
            logger.error(f"[Firestore] Failed writing task {task_id}: {e}")
            return False

    def project_timeline_event(self, case_id: str, event_data: Dict[str, Any]) -> bool:
        try:
            import uuid
            event_id = event_data.get("id") or str(uuid.uuid4())
            self.db.collection("cases").document(case_id).collection("execution").document(event_id).set(event_data, merge=True)
            return True
        except Exception as e:
            logger.error(f"[Firestore] Failed writing execution event for case {case_id}: {e}")
            return False

    def save_patient_summary(self, summary_text: str) -> bool:
        try:
            self.db.collection("Summary").document("Patient").set({"Summary": summary_text}, merge=True)
            logger.info("[Firestore] Saved full summary string to Summary/Patient document.")
            return True
        except Exception as e:
            logger.error(f"[Firestore] Failed writing Summary/Patient: {e}")
            return False

    def get_summary_text(self) -> Optional[str]:
        try:
            doc = self.db.collection("Summary").document("Patient").get()
            if doc.exists:
                data = doc.to_dict() or {}
                return data.get("Summary")
        except Exception as e:
            logger.error(f"[Firestore] Failed fetching Summary/Patient: {e}")
        return None

    def project_task_list(self, tasks: list) -> bool:
        try:
            batch = self.db.batch()
            tasks_ref = self.db.collection("tasks")
            for t in tasks:
                t_id = t.get("id") or t.get("task_id")
                if t_id:
                    batch.set(tasks_ref.document(t_id), t, merge=True)
            batch.commit()
            logger.info(f"[Firestore] Saved {len(tasks)} AI-generated tasks to canonical 'tasks' collection.")
            return True
        except Exception as e:
            logger.error(f"[Firestore] Failed bulk saving tasks: {e}")
            return False

    def clear_and_project_task_list(self, tasks: list) -> bool:
        try:
            tasks_ref = self.db.collection("tasks")
            existing_docs = tasks_ref.stream()
            delete_batch = self.db.batch()
            for doc in existing_docs:
                delete_batch.delete(doc.reference)
            delete_batch.commit()

            return self.project_task_list(tasks)
        except Exception as e:
            logger.error(f"[Firestore] Failed clearing and writing tasks: {e}")
            return False

    def replace_case_task_list(self, case_id: str, tasks: list) -> bool:
        try:
            tasks_ref = self.db.collection("tasks")
            batch = self.db.batch()
            for existing in tasks_ref.where("case_id", "==", case_id).stream():
                batch.delete(existing.reference)
            for task in tasks:
                task_id = task.get("id") or task.get("task_id")
                if task_id:
                    batch.set(tasks_ref.document(task_id), task, merge=True)
            batch.commit()
            logger.info(f"[Firestore] Replaced {len(tasks)} tasks for case {case_id}.")
            return True
        except Exception as e:
            logger.error(f"[Firestore] Failed replacing tasks for case {case_id}: {e}")
            return False


firestore_client = FirestoreProjectionService()
