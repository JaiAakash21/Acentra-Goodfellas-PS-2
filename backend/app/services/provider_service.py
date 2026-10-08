from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from app.errors import NotFound, Unprocessable
from app.schemas.provider import DISCLAIMER, ProviderMatch, ProviderMatchCreate, ProviderCreate
from app.services.audit_service import Actor, audit_op
from app.store import SERVER_TS, Op, create_op, update_op
from app.utils.common import new_id
from backend.app.integrations.firebase import get_db

MATCHABLE = {"APPOINTMENT", "TEST", "REFERRAL"}


# Member 1 functions
def match_providers(title: str, text: str, language: str, providers: list[dict], limit: int = 3) -> list[dict]:
    """Informational keyword/language matching only. Never claims clinical suitability or availability."""
    hay = f"{title} {text}".lower()
    out = []
    for p in providers:
        if not p.get("active", True) or not any(k.lower() in hay for k in p.get("keywords", [])):
            continue
        reasons = ["SPECIALTY_MATCH"]
        score = 0.75
        if language in p.get("languages", []):
            reasons.append("LANGUAGE_MATCH")
            score += 0.2
        out.append({"provider_id": p["provider_id"], "match_reasons": reasons, "score": round(score, 2)})
    return sorted(out, key=lambda m: -m["score"])[:limit]


def match_op(case_id: str, task_id: str, m: dict) -> tuple[Op, str]:
    mid = new_id("MATCH")
    doc = ProviderMatch(match_id=mid, case_id=case_id, task_id=task_id, provider_id=m["provider_id"],
                        match_reasons=m["match_reasons"], score=m["score"], disclaimer=DISCLAIMER
                        ).model_dump(mode="json")
    doc["created_at"] = SERVER_TS
    return create_op(f"cases/{case_id}/provider_matches/{mid}", doc), mid


def add_match(store, case_id: str, body: ProviderMatchCreate, actor: Actor) -> dict:
    task = store.get(f"tasks/{body.task_id}")
    if task is None or task["case_id"] != case_id:
        raise NotFound("Task not found in this case.")
    if store.get(f"providers/{body.provider_id}") is None:
        raise NotFound("Provider not found. Matches may only reference providers in the synthetic directory.")
    if task["type"] not in MATCHABLE:
        raise Unprocessable("Provider matches only apply to appointment, test or referral tasks.")
    op, mid = match_op(case_id, body.task_id, body.model_dump(exclude={"task_id", "provider_id"}) | {"provider_id": body.provider_id})
    links = dict(task["graph_links"])
    links["provider_match_ids"] = [*links.get("provider_match_ids", []), mid]
    store.apply([op, update_op(f"tasks/{body.task_id}", {"graph_links": links, "updated_at": SERVER_TS}),
                 audit_op(actor, "PROVIDER_MATCH_ADDED", "TASK", body.task_id, case_id, metadata={"match_id": mid})])
    return store.get(f"cases/{case_id}/provider_matches/{mid}")


# Member 4 Class Service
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

        candidates.sort(key=lambda p: float(p.get("rating") or 0.0), reverse=True)
        return candidates[0]
