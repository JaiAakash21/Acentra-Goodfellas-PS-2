import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from backend.app.integrations.firebase import get_db
from backend.app.schemas.knowledge import KnowledgeCreate, KnowledgeUpdate


class KnowledgeService:
    @staticmethod
    def create_knowledge_item(item_in: KnowledgeCreate) -> Dict[str, Any]:
        """
        Store a knowledge / wiki node in Firestore 'knowledge/{knowledgeId}'.
        Relationships (medication, clinical reason, warning sign, follow-up,
        timeline, safety rules) are represented as Firestore document references/IDs.
        """
        db = get_db()
        knowledge_id = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()

        doc_data = {
            "id": knowledge_id,
            **item_in.model_dump(),
            "created_at": now_iso,
            "updated_at": now_iso,
        }

        db.collection("knowledge").document(knowledge_id).set(doc_data)
        return doc_data

    @staticmethod
    def get_knowledge_by_id(knowledge_id: str) -> Optional[Dict[str, Any]]:
        """Fetch knowledge document from Firestore."""
        db = get_db()
        doc = db.collection("knowledge").document(knowledge_id).get()
        if not doc.exists:
            return None
        return doc.to_dict()

    @staticmethod
    def list_knowledge(category: Optional[str] = None) -> List[Dict[str, Any]]:
        """List knowledge items, optionally filtered by category."""
        db = get_db()
        query = db.collection("knowledge")
        if category:
            query = query.where("category", "==", category)

        items = [d.to_dict() for d in query.stream()]
        items.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
        return items

    @staticmethod
    def update_knowledge_item(knowledge_id: str, update_in: KnowledgeUpdate) -> Optional[Dict[str, Any]]:
        """Update relationships or content of knowledge document."""
        db = get_db()
        doc_ref = db.collection("knowledge").document(knowledge_id)
        if not doc_ref.get().exists:
            return None

        update_data = update_in.model_dump(exclude_unset=True)
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        doc_ref.update(update_data)
        return doc_ref.get().to_dict()
