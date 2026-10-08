import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from backend.app.integrations.firebase import get_db
from backend.app.schemas.case import CaseCreate, CaseUpdate, CaseRead, CaseStatus


class CaseService:
    @staticmethod
    def create_case(case_in: CaseCreate) -> Dict[str, Any]:
        """
        Create a new case in Firestore canonical collection 'cases/{caseId}'.
        Also ensures patient record exists in 'patients/{patientId}'.
        """
        db = get_db()
        case_id = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()

        case_data = {
            "id": case_id,
            "patient_id": case_in.patient_id,
            "synthetic_mrn": case_in.synthetic_mrn,
            "primary_diagnosis": case_in.primary_diagnosis,
            "summary": case_in.summary,
            "assigned_coordinator_id": case_in.assigned_coordinator_id,
            "discharge_date": case_in.discharge_date,
            "status": CaseStatus.PENDING.value,
            "created_at": now_iso,
            "updated_at": now_iso,
        }

        # 1. Write to canonical cases/{caseId}
        db.collection("cases").document(case_id).set(case_data)

        # 2. Write/update patients/{patientId}
        patient_ref = db.collection("patients").document(case_in.patient_id)
        if not patient_ref.get().exists:
            patient_ref.set({
                "patient_id": case_in.patient_id,
                "synthetic_mrn": case_in.synthetic_mrn,
                "created_at": now_iso,
                "active_case_id": case_id,
            })
        else:
            patient_ref.update({"active_case_id": case_id, "updated_at": now_iso})

        return case_data

    @staticmethod
    def get_case_by_id(case_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a case document from Firestore 'cases/{caseId}'."""
        db = get_db()
        doc = db.collection("cases").document(case_id).get()
        if not doc.exists:
            return None
        return doc.to_dict()

    @staticmethod
    def list_cases(skip: int = 0, limit: int = 50, patient_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List cases from Firestore 'cases' collection."""
        db = get_db()
        query = db.collection("cases")
        if patient_id:
            query = query.where("patient_id", "==", patient_id)
        
        docs = [d.to_dict() for d in query.stream()]
        # Sort by created_at descending
        docs.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
        return docs[skip : skip + limit]

    @staticmethod
    def update_case(case_id: str, case_update: CaseUpdate) -> Optional[Dict[str, Any]]:
        """Update case document in Firestore."""
        db = get_db()
        case_ref = db.collection("cases").document(case_id)
        doc = case_ref.get()
        if not doc.exists:
            return None

        update_data = case_update.model_dump(exclude_unset=True)
        # Normalize Enum values if present
        for k, v in update_data.items():
            if hasattr(v, "value"):
                update_data[k] = v.value

        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        case_ref.update(update_data)
        return case_ref.get().to_dict()
