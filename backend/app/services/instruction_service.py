import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from backend.app.integrations.firebase import get_db
from backend.app.schemas.instruction import InstructionCreate, InstructionUpdate


class InstructionService:
    @staticmethod
    def create_instruction(case_id: str, instruction_in: InstructionCreate) -> Dict[str, Any]:
        """Store clinical instruction in Firestore 'cases/{caseId}/instructions/{instructionId}'."""
        db = get_db()
        instruction_id = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()

        doc_data = {
            "id": instruction_id,
            "case_id": case_id,
            **instruction_in.model_dump(),
            "created_at": now_iso,
            "updated_at": now_iso,
        }

        db.collection("cases").document(case_id).collection("instructions").document(instruction_id).set(doc_data)

        # Log execution event
        exec_event_id = str(uuid.uuid4())
        db.collection("cases").document(case_id).collection("execution").document(exec_event_id).set({
            "id": exec_event_id,
            "event_type": "instruction_extracted",
            "instruction_id": instruction_id,
            "category": instruction_in.category,
            "source_document": instruction_in.source_document,
            "timestamp": now_iso,
        })

        return doc_data

    @staticmethod
    def get_instruction_by_id(case_id: str, instruction_id: str) -> Optional[Dict[str, Any]]:
        """Fetch instruction document from Firestore."""
        db = get_db()
        doc = db.collection("cases").document(case_id).collection("instructions").document(instruction_id).get()
        if not doc.exists:
            return None
        return doc.to_dict()

    @staticmethod
    def list_instructions_by_case(case_id: str) -> List[Dict[str, Any]]:
        """List all clinical instructions in 'cases/{caseId}/instructions'."""
        db = get_db()
        docs = db.collection("cases").document(case_id).collection("instructions").stream()
        instructions = [d.to_dict() for d in docs]
        instructions.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
        return instructions
