"""Creating synthetic patient records, optionally with a login account.

Every patient created here is marked synthetic and gets a generated
`SYN-` identifier, so a record in this system can never be mistaken for a real
MRN. Creating the login is optional: a hospital may want the case prepared
before the patient has an account.
"""

from __future__ import annotations

import secrets
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.core.logging import get_logger
from app.models.enums import AuditAction, UserRole
from app.models.identity import Hospital, Patient, User
from app.security.passwords import hash_password, validate_password_policy
from app.services import audit_service

logger = get_logger("carebridge.patients")

MRN_PREFIX = "SYN"


def generate_synthetic_mrn(db: Session, hospital: Hospital) -> str:
    """Allocate an unused synthetic identifier. Never a real MRN format."""
    for _ in range(12):
        candidate = f"{MRN_PREFIX}-{hospital.code}-{secrets.token_hex(3).upper()}"
        exists = db.execute(
            select(Patient.id).where(Patient.synthetic_mrn == candidate)
        ).scalar_one_or_none()
        if exists is None:
            return candidate
    raise ConflictError("Could not allocate a unique synthetic patient identifier.")


def create_patient(
    db: Session,
    *,
    hospital_id: int,
    full_name: str,
    actor_user_id: int,
    actor_role: str,
    synthetic_mrn: str | None = None,
    date_of_birth: date | None = None,
    sex: str | None = None,
    phone: str | None = None,
    preferred_language: str = "en",
    city: str | None = None,
    notes: str | None = None,
    login_email: str | None = None,
    login_password: str | None = None,
) -> tuple[Patient, User | None]:
    """Create a synthetic patient, and optionally the account they sign in with."""
    hospital = db.get(Hospital, hospital_id)
    if hospital is None or not hospital.is_active:
        raise NotFoundError("Hospital not found.")

    name = full_name.strip()
    if len(name) < 2:
        raise ValidationFailedError("Patient name is too short.")

    if synthetic_mrn:
        mrn = synthetic_mrn.strip().upper()
        if not mrn.startswith(f"{MRN_PREFIX}-"):
            raise ValidationFailedError(
                f"A synthetic identifier must start with '{MRN_PREFIX}-', so it "
                "cannot be confused with a real medical record number.",
                details={"example": f"{MRN_PREFIX}-{hospital.code}-0001"},
            )
        clash = db.execute(
            select(Patient.id).where(Patient.synthetic_mrn == mrn)
        ).scalar_one_or_none()
        if clash is not None:
            raise ConflictError("A patient with that identifier already exists.")
    else:
        mrn = generate_synthetic_mrn(db, hospital)

    account: User | None = None
    if login_email or login_password:
        if not (login_email and login_password):
            raise ValidationFailedError(
                "To create a login, supply both an email address and a password."
            )
        email = login_email.strip().lower()
        existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if existing is not None:
            raise ConflictError("An account with that email already exists.")

        issues = validate_password_policy(login_password)
        if issues:
            raise ValidationFailedError(
                "Password does not meet policy.", details={"issues": issues}
            )

        account = User(
            email=email,
            password_hash=hash_password(login_password),
            full_name=name,
            role=UserRole.PATIENT,
            preferred_language=preferred_language,
            timezone="Asia/Kolkata",
            is_active=True,
            is_demo_account=False,
        )
        db.add(account)
        db.flush()

    patient = Patient(
        user_id=account.id if account else None,
        hospital_id=hospital_id,
        synthetic_mrn=mrn,
        full_name=name,
        date_of_birth=date_of_birth,
        sex=(sex or "").strip() or None,
        phone=(phone or "").strip() or None,
        preferred_language=preferred_language,
        timezone="Asia/Kolkata",
        city=(city or "").strip() or None,
        notes=(notes or "").strip() or None,
        is_synthetic=True,
    )
    db.add(patient)
    db.flush()

    audit_service.record(
        db,
        action=AuditAction.PATIENT_CREATED,
        summary=(
            f"Synthetic patient {mrn} created"
            + (" with a login account." if account else " without a login account.")
        ),
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        hospital_id=hospital_id,
        patient_id=patient.id,
        object_type="patient",
        object_id=patient.id,
        meta={"synthetic_mrn": mrn, "has_login": account is not None},
    )
    db.commit()
    db.refresh(patient)
    if account is not None:
        db.refresh(account)
    return patient, account
