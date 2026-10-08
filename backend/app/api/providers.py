from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.schemas.provider import ProviderCreate, ProviderRead
from backend.app.services.provider_service import ProviderService
from backend.app.security.auth import get_current_user, CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.security.audit_context import record_audit_event

router = APIRouter(prefix="/providers", tags=["Providers"])


@router.get("", response_model=List[ProviderRead], summary="Search and list healthcare providers")
def list_providers(
    specialty: Optional[str] = None,
    zip_code: Optional[str] = None,
    in_network: Optional[bool] = None,
    accepting_new_patients: Optional[bool] = None,
    skip: int = 0,
    limit: int = 50,
    current_user: CurrentUser = Depends(get_current_user),
):
    return ProviderService.list_providers(
        specialty=specialty,
        zip_code=zip_code,
        in_network=in_network,
        accepting_new_patients=accepting_new_patients,
        skip=skip,
        limit=limit,
    )


@router.post("", response_model=ProviderRead, status_code=status.HTTP_201_CREATED, summary="Add synthetic provider record")
def create_provider(
    provider_in: ProviderCreate,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR])),
):
    provider = ProviderService.create_provider(provider_in)
    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="providers:create",
        entity="provider",
        entity_id=provider["id"],
        metadata={"name": provider["name"], "specialty": provider["specialty"]},
    )
    return provider


@router.get("/{provider_id}", response_model=ProviderRead, summary="Get provider details by ID")
def get_provider(
    provider_id: str,
    current_user: CurrentUser = Depends(get_current_user),
):
    provider = ProviderService.get_provider_by_id(provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")
    return provider


@router.get("/match/suggest", summary="Find best matching provider for a specialty and zip code")
def match_provider(
    specialty: str,
    zip_code: Optional[str] = None,
    current_user: CurrentUser = Depends(get_current_user),
):
    provider = ProviderService.match_provider_for_task(specialty=specialty, zip_code=zip_code)
    if not provider:
        raise HTTPException(status_code=404, detail=f"No matching provider found for specialty '{specialty}'")
    return provider
