import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from backend.app.integrations.firebase import get_db
from backend.app.schemas.provider import ProviderCreate


class ProviderService:
    @staticmethod
    def create_provider(provider_in: ProviderCreate) -> Dict[str, Any]:
        """Create a synthetic provider in Firestore 'providers/{providerId}'."""
        db = get_db()
        provider_id = str(uuid.uuid4())
        now_iso = datetime.now(timezone.utc).isoformat()

        provider_data = {
            "id": provider_id,
            **provider_in.model_dump(),
            "created_at": now_iso,
            "updated_at": now_iso,
        }

        db.collection("providers").document(provider_id).set(provider_data)
        return provider_data

    @staticmethod
    def get_provider_by_id(provider_id: str) -> Optional[Dict[str, Any]]:
        """Fetch provider by ID from Firestore."""
        db = get_db()
        doc = db.collection("providers").document(provider_id).get()
        if not doc.exists:
            return None
        return doc.to_dict()

    @staticmethod
    def list_providers(
        specialty: Optional[str] = None,
        zip_code: Optional[str] = None,
        in_network: Optional[bool] = None,
        accepting_new_patients: Optional[bool] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Query and filter providers from Firestore 'providers' collection."""
        db = get_db()
        docs = [d.to_dict() for d in db.collection("providers").stream()]

        # Filter in memory
        filtered = []
        for p in docs:
            if specialty and specialty.lower() not in p.get("specialty", "").lower():
                continue
            if zip_code and p.get("zip_code") != zip_code:
                continue
            if in_network is not None and p.get("in_network") != in_network:
                continue
            if accepting_new_patients is not None and p.get("accepting_new_patients") != accepting_new_patients:
                continue
            filtered.append(p)

        return filtered[skip : skip + limit]

    @staticmethod
    def match_provider_for_task(specialty: str, zip_code: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Match highest rated in-network provider accepting new patients."""
        candidates = ProviderService.list_providers(
            specialty=specialty,
            in_network=True,
            accepting_new_patients=True,
        )
        if not candidates:
            candidates = ProviderService.list_providers(specialty=specialty)
        if not candidates:
            return None

        # Sort by rating descending
        candidates.sort(key=lambda p: float(p.get("rating") or 0.0), reverse=True)
        return candidates[0]
