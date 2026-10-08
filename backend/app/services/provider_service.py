from __future__ import annotations

from app.errors import NotFound, Unprocessable
from app.schemas.provider import DISCLAIMER, ProviderMatch, ProviderMatchCreate
from app.services.audit_service import Actor, audit_op
from app.store import SERVER_TS, Op, create_op, update_op
from app.utils.common import new_id

MATCHABLE = {"APPOINTMENT", "TEST", "REFERRAL"}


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
