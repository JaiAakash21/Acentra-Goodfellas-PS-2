from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.dependencies import get_current_user, get_store_dep
from app.orchestration.transitions import PATIENT_VISIBLE
from app.schemas.provider import ProviderMatchCreate
from app.services import authorization_service as authz
from app.services import provider_service
from app.services.audit_service import Actor
from app.utils.common import ok

router = APIRouter(tags=["providers"])
CaseId = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{3,40}$")]


@router.get("/providers")
def providers(user=Depends(get_current_user), store=Depends(get_store_dep)):
    return ok(sorted(store.list("providers"), key=lambda p: p["provider_id"]))


@router.get("/cases/{case_id}/provider-matches")
def matches(case_id: CaseId, user=Depends(get_current_user), store=Depends(get_store_dep)):
    authz.get_case_for(store, user, case_id)
    ms = store.list(f"cases/{case_id}/provider_matches")
    if user["role"] == "PATIENT":
        vis = {t["task_id"] for t in store.list("tasks", {"case_id": case_id}) if t["status"] in PATIENT_VISIBLE}
        ms = [m for m in ms if m["task_id"] in vis]
    return ok({"case_id": case_id, "matches": ms})


@router.post("/cases/{case_id}/provider-matches", status_code=201)
def add_match(case_id: CaseId, body: ProviderMatchCreate, user=Depends(get_current_user), store=Depends(get_store_dep)):
    authz.require_roles(user, "COORDINATOR", "ADMIN")
    authz.get_case_for(store, user, case_id)
    return ok(provider_service.add_match(store, case_id, body, Actor(user["user_id"], user["role"])), "Match saved.")
