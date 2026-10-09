"""Admin portal endpoints: users, reference data, audit log, health.

Clinical evidence is not editable here, there is no impersonation, and the
destructive reset exists only in development and is audited.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.deps import CurrentUser, client_ip, require_admin, require_staff
from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationFailedError
from app.db.session import get_db, verify_mysql_connection
from app.models.directory import Facility, Provider, ProviderLanguage, ProviderService
from app.models.enums import AuditAction, Language, UserRole
from app.models.identity import Hospital, User, UserHospitalMembership
from app.models.ops import AuditLog
from app.schemas.common import AuditLogResponse, Page
from app.schemas.types import EmailAddress
from app.security.passwords import hash_password, validate_password_policy
from app.services import audit_service

router = APIRouter(prefix="/admin", tags=["admin"])


# --- Schemas ---------------------------------------------------------------


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    is_demo_account: bool
    preferred_language: str
    last_login_at: datetime | None = None
    created_at: datetime
    hospital_ids: list[int] = []


class UserCreateRequest(BaseModel):
    email: EmailAddress
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=10, max_length=256)
    role: UserRole
    hospital_ids: list[int] = Field(default_factory=list)
    preferred_language: str = "en"


class UserUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=160)
    role: UserRole | None = None
    is_active: bool | None = None
    hospital_ids: list[int] | None = None
    preferred_language: str | None = Field(default=None, max_length=8)


class FacilityRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    code: str = Field(min_length=2, max_length=40)
    facility_type: str = Field(max_length=60)
    city: str = Field(min_length=1, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    address_line: str | None = Field(default=None, max_length=300)
    phone: str | None = Field(default=None, max_length=40)
    opening_hours_text: str | None = Field(default=None, max_length=200)
    is_active: bool = True


class ProviderRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=200)
    code: str = Field(min_length=2, max_length=40)
    provider_type: str = Field(max_length=60)
    specialty: str | None = Field(default=None, max_length=120)
    qualification_text: str | None = Field(default=None, max_length=200)
    facility_id: int | None = None
    phone: str | None = Field(default=None, max_length=40)
    is_active: bool = True


class ServiceRequest(BaseModel):
    service_code: str = Field(min_length=1, max_length=60)
    service_name: str = Field(min_length=1, max_length=160)
    service_category: str = Field(max_length=60)
    is_active: bool = True


class LanguageRequest(BaseModel):
    language: Language


# --- Users -----------------------------------------------------------------


def _to_user(user: User) -> UserResponse:
    payload = UserResponse.model_validate(user)
    payload.hospital_ids = [m.hospital_id for m in user.memberships if m.is_active]
    return payload


@router.get("/users", response_model=Page[UserResponse], summary="List users")
def list_users(
    role: UserRole | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _current: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Page[UserResponse]:
    stmt = select(User).options(selectinload(User.memberships))
    count_stmt = select(func.count(User.id))
    if role is not None:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)
    total = db.execute(count_stmt).scalar_one()
    rows = db.execute(stmt.order_by(User.id).limit(limit).offset(offset)).scalars().all()
    return Page[UserResponse](
        items=[_to_user(u) for u in rows], total=total, limit=limit, offset=offset
    )


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user",
)
def create_user(
    payload: UserCreateRequest,
    current: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserResponse:
    issues = validate_password_policy(payload.password)
    if issues:
        raise ValidationFailedError("Password does not meet policy.", details={"issues": issues})

    email = payload.email.lower().strip()
    if db.execute(select(User.id).where(User.email == email)).scalar_one_or_none():
        raise ConflictError("A user with that email already exists.")

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role=payload.role,
        preferred_language=payload.preferred_language,
        is_active=True,
        is_demo_account=False,
    )
    db.add(user)
    db.flush()

    for hospital_id in payload.hospital_ids:
        if db.get(Hospital, hospital_id) is None:
            raise ValidationFailedError(f"Hospital {hospital_id} does not exist.")
        db.add(UserHospitalMembership(user_id=user.id, hospital_id=hospital_id))

    audit_service.record(
        db,
        action=AuditAction.USER_CREATED,
        summary=f"User {user.email} created with role {user.role.value}.",
        actor_user_id=current.id,
        actor_role=current.role.value,
        object_type="user",
        object_id=user.id,
        meta={"role": user.role.value, "hospital_ids": payload.hospital_ids},
    )
    db.commit()
    db.refresh(user)
    return _to_user(user)


@router.patch("/users/{user_id}", response_model=UserResponse, summary="Update a user")
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    current: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserResponse:
    user = db.execute(
        select(User).options(selectinload(User.memberships)).where(User.id == user_id)
    ).scalar_one_or_none()
    if user is None:
        raise NotFoundError("User not found.")

    if payload.role is not None and payload.role != user.role:
        if user.id == current.id:
            raise ForbiddenError("You cannot change your own role.")
        previous = user.role.value
        user.role = payload.role
        audit_service.record(
            db,
            action=AuditAction.ROLE_CHANGED,
            summary=f"Role for {user.email} changed from {previous} to {payload.role.value}.",
            actor_user_id=current.id,
            actor_role=current.role.value,
            object_type="user",
            object_id=user.id,
            meta={"from": previous, "to": payload.role.value},
        )

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.preferred_language is not None:
        user.preferred_language = payload.preferred_language
    if payload.is_active is not None and payload.is_active != user.is_active:
        if user.id == current.id and not payload.is_active:
            raise ForbiddenError("You cannot deactivate your own account.")
        user.is_active = payload.is_active
        audit_service.record(
            db,
            action=AuditAction.USER_DEACTIVATED if not payload.is_active else AuditAction.ROLE_CHANGED,
            summary=f"User {user.email} {'deactivated' if not payload.is_active else 'reactivated'}.",
            actor_user_id=current.id,
            actor_role=current.role.value,
            object_type="user",
            object_id=user.id,
        )

    if payload.hospital_ids is not None:
        for membership in user.memberships:
            membership.is_active = membership.hospital_id in payload.hospital_ids
        existing = {m.hospital_id for m in user.memberships}
        for hospital_id in payload.hospital_ids:
            if hospital_id not in existing:
                if db.get(Hospital, hospital_id) is None:
                    raise ValidationFailedError(f"Hospital {hospital_id} does not exist.")
                db.add(UserHospitalMembership(user_id=user.id, hospital_id=hospital_id))

    db.commit()
    db.refresh(user)
    return _to_user(user)


# --- Reference data --------------------------------------------------------


@router.get("/hospitals", summary="List hospitals")
def list_hospitals(
    _current: CurrentUser = Depends(require_staff), db: Session = Depends(get_db)
) -> list[dict]:
    rows = db.execute(select(Hospital).order_by(Hospital.name)).scalars().all()
    return [
        {
            "id": h.id,
            "name": h.name,
            "code": h.code,
            "city": h.city,
            "is_synthetic": h.is_synthetic,
            "is_active": h.is_active,
        }
        for h in rows
    ]


@router.get("/facilities", summary="List facilities")
def list_facilities(
    _current: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)
) -> list[dict]:
    rows = db.execute(select(Facility).order_by(Facility.name)).scalars().all()
    return [
        {
            "id": f.id,
            "name": f.name,
            "code": f.code,
            "facility_type": f.facility_type,
            "city": f.city,
            "state": f.state,
            "address_line": f.address_line,
            "phone": f.phone,
            "is_active": f.is_active,
            "is_synthetic": f.is_synthetic,
        }
        for f in rows
    ]


@router.post("/facilities", status_code=status.HTTP_201_CREATED, summary="Create a facility")
def create_facility(
    payload: FacilityRequest,
    current: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    if db.execute(select(Facility.id).where(Facility.code == payload.code)).scalar_one_or_none():
        raise ConflictError("A facility with that code already exists.")
    facility = Facility(**payload.model_dump(), is_synthetic=True)
    db.add(facility)
    db.flush()
    audit_service.record(
        db,
        action=AuditAction.ADMIN_REFERENCE_DATA_CHANGED,
        summary=f"Synthetic facility '{facility.name}' created.",
        actor_user_id=current.id,
        actor_role=current.role.value,
        object_type="facility",
        object_id=facility.id,
    )
    db.commit()
    return {"id": facility.id, "name": facility.name, "code": facility.code}


@router.post("/providers", status_code=status.HTTP_201_CREATED, summary="Create a provider")
def create_provider(
    payload: ProviderRequest,
    current: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    if db.execute(select(Provider.id).where(Provider.code == payload.code)).scalar_one_or_none():
        raise ConflictError("A provider with that code already exists.")
    if payload.facility_id is not None and db.get(Facility, payload.facility_id) is None:
        raise ValidationFailedError("Facility does not exist.")
    provider = Provider(**payload.model_dump(), is_synthetic=True)
    db.add(provider)
    db.flush()
    audit_service.record(
        db,
        action=AuditAction.ADMIN_REFERENCE_DATA_CHANGED,
        summary=f"Synthetic provider '{provider.display_name}' created.",
        actor_user_id=current.id,
        actor_role=current.role.value,
        object_type="provider",
        object_id=provider.id,
    )
    db.commit()
    return {"id": provider.id, "display_name": provider.display_name, "code": provider.code}


@router.patch("/providers/{provider_id}", summary="Update a provider")
def update_provider(
    provider_id: int,
    payload: ProviderRequest,
    current: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    provider = db.get(Provider, provider_id)
    if provider is None:
        raise NotFoundError("Provider not found.")
    for key, value in payload.model_dump().items():
        setattr(provider, key, value)
    audit_service.record(
        db,
        action=AuditAction.ADMIN_REFERENCE_DATA_CHANGED,
        summary=f"Synthetic provider '{provider.display_name}' updated.",
        actor_user_id=current.id,
        actor_role=current.role.value,
        object_type="provider",
        object_id=provider.id,
    )
    db.commit()
    return {"id": provider.id, "display_name": provider.display_name}


@router.post(
    "/providers/{provider_id}/services",
    status_code=status.HTTP_201_CREATED,
    summary="Attach a service to a provider",
)
def add_service(
    provider_id: int,
    payload: ServiceRequest,
    current: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    provider = db.get(Provider, provider_id)
    if provider is None:
        raise NotFoundError("Provider not found.")
    existing = db.execute(
        select(ProviderService).where(
            ProviderService.provider_id == provider_id,
            ProviderService.service_code == payload.service_code.upper(),
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("That provider already offers this service.")
    service = ProviderService(
        provider_id=provider_id,
        service_code=payload.service_code.upper(),
        service_name=payload.service_name,
        service_category=payload.service_category,
        is_active=payload.is_active,
    )
    db.add(service)
    db.flush()
    audit_service.record(
        db,
        action=AuditAction.ADMIN_REFERENCE_DATA_CHANGED,
        summary=f"Service {service.service_code} added to '{provider.display_name}'.",
        actor_user_id=current.id,
        actor_role=current.role.value,
        object_type="provider_service",
        object_id=service.id,
    )
    db.commit()
    return {"id": service.id, "service_code": service.service_code}


@router.post(
    "/providers/{provider_id}/languages",
    status_code=status.HTTP_201_CREATED,
    summary="Record a language a provider speaks",
)
def add_language(
    provider_id: int,
    payload: LanguageRequest,
    current: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    provider = db.get(Provider, provider_id)
    if provider is None:
        raise NotFoundError("Provider not found.")
    existing = db.execute(
        select(ProviderLanguage).where(
            ProviderLanguage.provider_id == provider_id,
            ProviderLanguage.language == payload.language,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("That language is already recorded for this provider.")
    row = ProviderLanguage(provider_id=provider_id, language=payload.language)
    db.add(row)
    db.flush()
    audit_service.record(
        db,
        action=AuditAction.ADMIN_REFERENCE_DATA_CHANGED,
        summary=f"Language {payload.language.value} recorded for '{provider.display_name}'.",
        actor_user_id=current.id,
        actor_role=current.role.value,
        object_type="provider_language",
        object_id=row.id,
    )
    db.commit()
    return {"id": row.id, "language": row.language.value}


# --- Audit and health ------------------------------------------------------


@router.get("/audit-logs", response_model=Page[AuditLogResponse], summary="Audit log")
def audit_logs(
    action: AuditAction | None = Query(default=None),
    patient_id: int | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> Page[AuditLogResponse]:
    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))

    # Hospital staff see only events inside their own hospital scope.
    if not current.is_admin:
        if not current.hospital_ids:
            return Page[AuditLogResponse](items=[], total=0, limit=limit, offset=offset)
        stmt = stmt.where(AuditLog.hospital_id.in_(current.hospital_ids))
        count_stmt = count_stmt.where(AuditLog.hospital_id.in_(current.hospital_ids))
    if action is not None:
        stmt = stmt.where(AuditLog.action == action)
        count_stmt = count_stmt.where(AuditLog.action == action)
    if patient_id is not None:
        stmt = stmt.where(AuditLog.patient_id == patient_id)
        count_stmt = count_stmt.where(AuditLog.patient_id == patient_id)

    total = db.execute(count_stmt).scalar_one()
    rows = db.execute(
        stmt.order_by(AuditLog.id.desc()).limit(limit).offset(offset)
    ).scalars().all()
    return Page[AuditLogResponse](
        items=[AuditLogResponse.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/system-health", summary="System health for the admin portal")
def system_health(
    _current: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)
) -> dict:
    settings = get_settings()
    info = verify_mysql_connection()
    counts = {}
    for label, model in [
        ("users", User),
        ("hospitals", Hospital),
        ("providers", Provider),
        ("facilities", Facility),
        ("audit_logs", AuditLog),
    ]:
        counts[label] = db.execute(select(func.count(model.id))).scalar_one()

    return {
        "environment": settings.app_env,
        "database": info,
        "row_counts": counts,
        "extraction_engine": settings.effective_extraction_engine,
        "gemini_configured": settings.gemini_configured,
        "notice": (
            "All clinical, provider and facility data in this deployment is "
            "synthetic. CareBridge makes no claim of regulatory compliance."
        ),
    }
