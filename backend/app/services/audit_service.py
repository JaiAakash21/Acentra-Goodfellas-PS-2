from typing import List, Optional, Dict, Any
from backend.app.integrations.firebase import get_db
from backend.app.security.audit_context import record_audit_event


class AuditService:
    @staticmethod
    def list_logs(
        case_id: Optional[str] = None,
        entity: Optional[str] = None,
        actor: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Query append-only audit trail from Firestore.
        If case_id is specified, queries cases/{caseId}/audit; otherwise top-level audit collection.
        """
        db = get_db()
        if case_id:
            query = db.collection("cases").document(case_id).collection("audit")
        else:
            query = db.collection("audit")

        docs = [d.to_dict() for d in query.stream()]

        # Filter in memory
        filtered = []
        for log in docs:
            if entity and log.get("entity") != entity:
                continue
            if actor and log.get("actor") != actor:
                continue
            filtered.append(log)

        filtered.sort(key=lambda x: str(x.get("timestamp", "")), reverse=True)
        return filtered[skip : skip + limit]
