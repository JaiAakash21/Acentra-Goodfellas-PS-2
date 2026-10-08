from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.dependencies import get_current_user, get_store_dep
from app.schemas.case import CaseCreate, ExtractRequest
from app.services import authorization_service as authz
from app.services import case_service, execution_service
from app.utils.common import ok

router = APIRouter(prefix="/cases", tags=["cases"])
CaseId = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{3,40}$")]


@router.post("", status_code=201)
def create_case(body: CaseCreate, user=Depends(get_current_user), store=Depends(get_store_dep)):
    return ok(case_service.create_case(store, user, body), "Case created.")


@router.get("")
def list_cases(user=Depends(get_current_user), store=Depends(get_store_dep)):
    return ok(case_service.list_cases(store, user))


@router.get("/{case_id}")
def get_case(case_id: CaseId, user=Depends(get_current_user), store=Depends(get_store_dep)):
    case = authz.get_case_for(store, user, case_id)
    if user["role"] == "PATIENT":
        case = {k: v for k, v in case.items() if k not in ("pipeline_trace", "blocked_instruction_count")}
    return ok(case)


@router.post("/{case_id}/extract")
def extract(case_id: CaseId, body: ExtractRequest | None = None, user=Depends(get_current_user),
            store=Depends(get_store_dep)):
    res = case_service.extract_case(store, user, case_id, body or ExtractRequest())
    msg = "Extraction complete. Items routed to human review." if res["paused_for_review"] else "Extraction complete."
    return ok(res, msg)


@router.get("/{case_id}/instructions")
def instructions(case_id: CaseId, user=Depends(get_current_user), store=Depends(get_store_dep)):
    return ok({"case_id": case_id, "instructions": case_service.list_instructions(store, user, case_id)})


@router.get("/{case_id}/timeline")
def timeline(case_id: CaseId, user=Depends(get_current_user), store=Depends(get_store_dep)):
    return ok({"case_id": case_id, "events": case_service.timeline(store, user, case_id)})


@router.get("/{case_id}/execution-summary")
def execution_summary(case_id: CaseId, user=Depends(get_current_user), store=Depends(get_store_dep)):
    authz.require_roles(user, "COORDINATOR", "REVIEWER", "ADMIN")  # doctor/care-team facing
    authz.get_case_for(store, user, case_id)
    return ok(execution_service.build_summary(store, case_id))
