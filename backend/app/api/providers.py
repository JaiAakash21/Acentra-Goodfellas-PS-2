from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.db.session import get_db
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
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    providers = ProviderService.list_providers(
        db, specialty=specialty, zip_code=zip_code, skip=skip, limit=limit
    )
    record_audit_event(
        db=db,
        user=current_user,
        action="providers:search",
        resource_type="providers",
        details=f"Provider search specialty={specialty}, zip={zip_code}",
    )
    return providers


@router.post("", response_model=ProviderRead, status_code=status.HTTP_201_CREATED, summary="Add synthetic provider record")
def create_provider(
    provider_in: ProviderCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR])),
):
    provider = ProviderService.create_provider(db, provider_in)
    record_audit_event(
        db=db,
        user=current_user,
        action="providers:create",
        resource_type="provider",
        resource_id=provider.id,
        details=f"Created synthetic provider '{provider.name}' ({provider.specialty})",
    )
    return provider


@router.get("/{provider_id}", response_model=ProviderRead, summary="Get provider details by ID")
def get_provider(
    provider_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    provider = ProviderService.get_provider_by_id(db, provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")
    return provider
