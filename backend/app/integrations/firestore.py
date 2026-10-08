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


firestore_client = FirestoreProjectionService()
