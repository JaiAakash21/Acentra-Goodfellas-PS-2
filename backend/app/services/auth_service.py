"""Login, refresh-token rotation with reuse detection, logout, password change."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ForbiddenError, UnauthorizedError, ValidationFailedError
from app.core.logging import get_logger
from app.models.enums import AuditAction, UserRole
from app.models.identity import RefreshToken, User
from app.security.passwords import (
    hash_password,
    needs_rehash,
    validate_password_policy,
    verify_password,
)
from app.security.tokens import (
    create_access_token,
    generate_csrf_token,
    generate_refresh_token,
    hash_refresh_token,
    refresh_expiry,
)
from app.services import audit_service

logger = get_logger("carebridge.auth")

MAX_FAILED_LOGINS = 8
LOCKOUT_MINUTES = 15


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _load_user_by_email(db: Session, email: str) -> User | None:
    return db.execute(
        select(User)
        .options(selectinload(User.memberships), selectinload(User.patient))
        .where(User.email == email.lower().strip())
    ).scalar_one_or_none()


def _issue_tokens(
    db: Session,
    user: User,
    *,
    family_id: str | None = None,
    session_id: str | None = None,
    ip: str | None = None,
    user_agent: str | None = None,
) -> tuple[str, datetime, str, str]:
    """Create an access token plus a fresh refresh token in the same family."""
    sid = session_id or secrets.token_urlsafe(16)
    fam = family_id or secrets.token_urlsafe(16)

    access_token, expires_at = create_access_token(
        user_id=user.id,
        role=user.role.value,
        session_id=sid,
        patient_id=user.patient.id if user.patient else None,
        hospital_ids=user.hospital_ids,
    )
    raw_refresh = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_refresh),
            family_id=fam,
            session_id=sid,
            expires_at=refresh_expiry(),
            user_agent=(user_agent or "")[:255] or None,
            ip_address=ip,
        )
    )
    return access_token, expires_at, raw_refresh, sid


def login(
    db: Session,
    *,
    email: str,
    password: str,
    ip: str | None = None,
    user_agent: str | None = None,
) -> tuple[User, str, datetime, str, str]:
    """Returns (user, access_token, expires_at, raw_refresh_token, csrf_token)."""
    user = _load_user_by_email(db, email)

    # Uniform failure message so the endpoint does not confirm which emails exist.
    invalid = UnauthorizedError("Invalid email or password.")

    if user is None:
        audit_service.record(
            db,
            action=AuditAction.LOGIN_FAILURE,
            summary="Login failed: unknown email.",
            actor_label=email[:160],
            ip_address=ip,
            user_agent=user_agent,
            success=False,
        )
        db.commit()
        raise invalid

    if user.locked_until and user.locked_until > _utcnow():
        audit_service.record(
            db,
            action=AuditAction.LOGIN_FAILURE,
            summary="Login blocked: account temporarily locked.",
            actor_user_id=user.id,
            actor_role=user.role.value,
            ip_address=ip,
            user_agent=user_agent,
            success=False,
        )
        db.commit()
        raise UnauthorizedError(
            "Account is temporarily locked after repeated failed attempts. "
            "Please try again later."
        )

    if not user.is_active:
        audit_service.record(
            db,
            action=AuditAction.LOGIN_FAILURE,
            summary="Login failed: account inactive.",
            actor_user_id=user.id,
            actor_role=user.role.value,
            ip_address=ip,
            user_agent=user_agent,
            success=False,
        )
        db.commit()
        raise invalid

    if not verify_password(password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= MAX_FAILED_LOGINS:
            user.locked_until = _utcnow() + timedelta(minutes=LOCKOUT_MINUTES)
            user.failed_login_count = 0
        audit_service.record(
            db,
            action=AuditAction.LOGIN_FAILURE,
            summary="Login failed: bad password.",
            actor_user_id=user.id,
            actor_role=user.role.value,
            ip_address=ip,
            user_agent=user_agent,
            meta={"locked": user.locked_until is not None},
            success=False,
        )
        db.commit()
        raise invalid

    # Success.
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = _utcnow()

    access_token, expires_at, raw_refresh, _sid = _issue_tokens(
        db, user, ip=ip, user_agent=user_agent
    )
    csrf = generate_csrf_token()

    audit_service.record(
        db,
        action=AuditAction.LOGIN_SUCCESS,
        summary="Login succeeded.",
        actor_user_id=user.id,
        actor_role=user.role.value,
        actor_label=user.email,
        ip_address=ip,
        user_agent=user_agent,
    )
    db.commit()
    return user, access_token, expires_at, raw_refresh, csrf


def _revoke_family(db: Session, family_id: str, reason: str) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_utcnow(), revoked_reason=reason)
    )


def refresh(
    db: Session,
    *,
    raw_refresh_token: str,
    ip: str | None = None,
    user_agent: str | None = None,
) -> tuple[User, str, datetime, str, str]:
    """Rotate a refresh token. Replaying a used token kills the whole family."""
    token_hash = hash_refresh_token(raw_refresh_token)
    record = db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).scalar_one_or_none()

    if record is None:
        raise UnauthorizedError("Invalid refresh token.")

    if record.revoked_at is not None:
        # Replaying a token that was rotated away is genuine reuse: the family
        # is treated as compromised. A token revoked for any other reason
        # (logout, password change, an earlier reuse) is simply rejected — it
        # is not fresh evidence of an attack, so it must not inflate the
        # reuse-detection signal.
        if record.revoked_reason == "ROTATED":
            _revoke_family(db, record.family_id, "REUSE_DETECTED")
            audit_service.record(
                db,
                action=AuditAction.TOKEN_REUSE_DETECTED,
                summary="Refresh token reuse detected; session family revoked.",
                actor_user_id=record.user_id,
                ip_address=ip,
                user_agent=user_agent,
                meta={"family_id": record.family_id},
                success=False,
            )
            db.commit()
            raise UnauthorizedError(
                "Refresh token has already been used. Please sign in again."
            )

        db.commit()
        raise UnauthorizedError("This session has ended. Please sign in again.")

    if record.expires_at <= _utcnow():
        record.revoked_at = _utcnow()
        record.revoked_reason = "EXPIRED"
        db.commit()
        raise UnauthorizedError("Refresh token has expired. Please sign in again.")

    user = db.execute(
        select(User)
        .options(selectinload(User.memberships), selectinload(User.patient))
        .where(User.id == record.user_id)
    ).scalar_one_or_none()
    if user is None or not user.is_active:
        raise UnauthorizedError("Account is not active.")

    access_token, expires_at, raw_new_refresh, _sid = _issue_tokens(
        db,
        user,
        family_id=record.family_id,
        session_id=record.session_id,
        ip=ip,
        user_agent=user_agent,
    )
    record.revoked_at = _utcnow()
    record.revoked_reason = "ROTATED"
    record.replaced_by_hash = hash_refresh_token(raw_new_refresh)

    audit_service.record(
        db,
        action=AuditAction.TOKEN_REFRESH,
        summary="Access token refreshed.",
        actor_user_id=user.id,
        actor_role=user.role.value,
        ip_address=ip,
        user_agent=user_agent,
    )
    db.commit()
    return user, access_token, expires_at, raw_new_refresh, generate_csrf_token()


def logout(
    db: Session,
    *,
    user_id: int,
    raw_refresh_token: str | None,
    session_id: str | None = None,
    ip: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Revoke the presented refresh token's family, or the whole session."""
    if raw_refresh_token:
        record = db.execute(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_refresh_token(raw_refresh_token)
            )
        ).scalar_one_or_none()
        if record is not None and record.user_id == user_id:
            _revoke_family(db, record.family_id, "LOGOUT")
    elif session_id:
        db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.session_id == session_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=_utcnow(), revoked_reason="LOGOUT")
        )

    audit_service.record(
        db,
        action=AuditAction.LOGOUT,
        summary="User logged out.",
        actor_user_id=user_id,
        ip_address=ip,
        user_agent=user_agent,
    )
    db.commit()


def change_password(
    db: Session,
    *,
    user_id: int,
    current_password: str,
    new_password: str,
    ip: str | None = None,
    user_agent: str | None = None,
) -> None:
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("Account is not active.")

    if not verify_password(current_password, user.password_hash):
        audit_service.record(
            db,
            action=AuditAction.LOGIN_FAILURE,
            summary="Password change failed: current password incorrect.",
            actor_user_id=user.id,
            actor_role=user.role.value,
            ip_address=ip,
            success=False,
        )
        db.commit()
        raise UnauthorizedError("Current password is incorrect.")

    issues = validate_password_policy(new_password)
    if issues:
        raise ValidationFailedError("Password does not meet policy.", details={"issues": issues})

    if verify_password(new_password, user.password_hash):
        raise ValidationFailedError("New password must differ from the current password.")

    user.password_hash = hash_password(new_password)
    user.password_changed_at = _utcnow()
    # Every existing session is invalidated by a password change.
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=_utcnow(), revoked_reason="PASSWORD_CHANGED")
    )
    audit_service.record(
        db,
        action=AuditAction.PASSWORD_CHANGED,
        summary="Password changed; all sessions revoked.",
        actor_user_id=user.id,
        actor_role=user.role.value,
        ip_address=ip,
        user_agent=user_agent,
    )
    db.commit()


def build_current_user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.value,
        "preferred_language": user.preferred_language,
        "timezone": user.timezone,
        "patient_id": user.patient.id if user.patient else None,
        "synthetic_mrn": user.patient.synthetic_mrn if user.patient else None,
        "hospitals": [
            {
                "id": m.hospital.id,
                "name": m.hospital.name,
                "code": m.hospital.code,
                "city": m.hospital.city,
            }
            for m in user.memberships
            if m.is_active and m.hospital is not None
        ],
        "last_login_at": user.last_login_at,
        "is_demo_account": user.is_demo_account,
    }


def assert_can_manage_roles(role: UserRole) -> None:
    if role != UserRole.ADMIN:
        raise ForbiddenError("Only administrators may change roles.")
