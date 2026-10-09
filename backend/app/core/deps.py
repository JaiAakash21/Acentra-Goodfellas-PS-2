"""Request-scoped auth dependencies and object-level scope helpers.

Role, patient id and hospital scope always come from the signed token and are
re-checked against the database. Nothing the client sends in a body or query
string is trusted for authorization. There is no demo-user fallback: a missing
or invalid token is a 401, in every environment.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.logging import actor_ctx
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.identity import Patient, User
from app.security.tokens import ACCESS_COOKIE_NAME, decode_access_token


@dataclass
class CurrentUser:
    id: int
    email: str
    full_name: str
    role: UserRole
    session_id: str
    patient_id: int | None = None
    hospital_ids: list[int] = field(default_factory=list)
    user: User | None = None

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    @property
    def is_patient(self) -> bool:
        return self.role == UserRole.PATIENT

    @property
    def is_hospital_authority(self) -> bool:
        return self.role == UserRole.HOSPITAL_AUTHORITY


def _extract_token(request: Request) -> str | None:
    auth = request.headers.get("Authorization")
    if auth and auth.lower().startswith("bearer "):
        candidate = auth[7:].strip()
        if candidate:
            return candidate
    cookie = request.cookies.get(ACCESS_COOKIE_NAME)
    return cookie or None


def get_current_user(
    request: Request, db: Session = Depends(get_db)
) -> CurrentUser:
    token = _extract_token(request)
    if not token:
        raise UnauthorizedError("Authentication required.")

    payload = decode_access_token(token)
    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        raise UnauthorizedError("Invalid access token subject.")

    user = db.execute(
        select(User)
        .options(selectinload(User.memberships), selectinload(User.patient))
        .where(User.id == user_id)
    ).scalar_one_or_none()

    if user is None or not user.is_active:
        # Token may be valid but the account is gone or disabled.
        raise UnauthorizedError("Account is not active.")

    # Re-derive authorization facts from the database, not from the token body.
    patient_id = user.patient.id if user.patient else None
    hospital_ids = user.hospital_ids

    actor_ctx.set(f"user:{user.id}:{user.role.value}")
    return CurrentUser(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        session_id=str(payload.get("sid", "")),
        patient_id=patient_id,
        hospital_ids=hospital_ids,
        user=user,
    )


def require_roles(*roles: UserRole):
    """Dependency factory enforcing a role allow-list."""

    allowed = set(roles)

    def _dependency(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current.role not in allowed:
            raise ForbiddenError(
                "Your role does not have access to this resource.",
                details={"required_roles": sorted(r.value for r in allowed)},
            )
        return current

    return _dependency


require_patient = require_roles(UserRole.PATIENT)
require_hospital = require_roles(UserRole.HOSPITAL_AUTHORITY)
require_admin = require_roles(UserRole.ADMIN)
require_staff = require_roles(UserRole.HOSPITAL_AUTHORITY, UserRole.ADMIN)


# --- Object-level scope ----------------------------------------------------


def assert_hospital_scope(current: CurrentUser, hospital_id: int) -> None:
    """A hospital authority may only act inside hospitals they belong to."""
    if current.is_admin:
        return
    if current.is_hospital_authority and hospital_id in current.hospital_ids:
        return
    raise ForbiddenError("This case is outside your authorized hospital scope.")


def assert_patient_scope(current: CurrentUser, patient_id: int) -> None:
    """A patient may only reach their own records."""
    if current.is_admin:
        return
    if current.is_patient:
        if current.patient_id is not None and current.patient_id == patient_id:
            return
        # Privacy-preserving: do not confirm that another patient exists.
        raise NotFoundError("Patient not found.")
    if current.is_hospital_authority:
        return  # caller must additionally check hospital scope
    raise ForbiddenError("Not permitted.")


def resolve_self_patient(current: CurrentUser, db: Session) -> Patient:
    if not current.is_patient or current.patient_id is None:
        raise ForbiddenError("This endpoint is only available to patient accounts.")
    patient = db.get(Patient, current.patient_id)
    if patient is None:
        raise NotFoundError("Patient profile not found.")
    return patient


def client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    return request.client.host if request.client else None
