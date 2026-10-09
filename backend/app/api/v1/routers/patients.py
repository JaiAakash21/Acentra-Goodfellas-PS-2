"""Patient profile and plan-overview endpoints."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import (
    CurrentUser,
    assert_hospital_scope,
    assert_patient_scope,
    get_current_user,
    require_patient,
    require_staff,
    resolve_self_patient,
)
from app.core.errors import NotFoundError
from app.db.session import get_db
from app.models.clinical import DischargeCase, ExtractedInstruction, WarningSign
from app.models.enums import InstructionStatus, InstructionType
from app.models.identity import Patient
from app.schemas.common import SYNTHETIC_NOTICE
from app.schemas.types import EmailAddress
from app.services import patient_service, task_service

router = APIRouter(prefix="/patients", tags=["patients"])


class PatientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    hospital_id: int
    synthetic_mrn: str
    full_name: str
    date_of_birth: date | None = None
    sex: str | None = None
    preferred_language: str
    timezone: str
    city: str | None = None
    is_synthetic: bool


class WarningBanner(BaseModel):
    instruction_id: int
    sign_text: str
    action_text: str | None = None
    severity_label: str | None = None


class PlanOverview(BaseModel):
    patient: PatientResponse
    case_id: int | None = None
    case_reference: str | None = None
    case_status: str | None = None
    primary_diagnosis_text: str | None = None
    discharge_date: date | None = None
    hospital_name: str | None = None
    progress: dict[str, Any]
    warning_signs: list[WarningBanner]
    pending_review_count: int
    notice: str = SYNTHETIC_NOTICE
    disclaimer: str = (
        "CareBridge organises and explains what your discharge summary says. It "
        "does not diagnose, prescribe, or give medical advice. Items that needed "
        "a clinician's check are not shown until the hospital reviews them."
    )


def _latest_case(db: Session, patient_id: int) -> DischargeCase | None:
    return db.execute(
        select(DischargeCase)
        .options(selectinload(DischargeCase.hospital))
        .where(DischargeCase.patient_id == patient_id)
        .order_by(DischargeCase.id.desc())
    ).scalars().first()


def _approved_warnings(db: Session, patient_id: int) -> list[WarningBanner]:
    """Only warning wording a human (or the gate) has approved is shown."""
    rows = db.execute(
        select(ExtractedInstruction, WarningSign)
        .join(WarningSign, WarningSign.instruction_id == ExtractedInstruction.id)
        .join(DischargeCase, DischargeCase.id == ExtractedInstruction.case_id)
        .where(
            DischargeCase.patient_id == patient_id,
            WarningSign.is_approved.is_(True),
            ExtractedInstruction.status.in_(
                [InstructionStatus.VALIDATED_SAFE, InstructionStatus.HUMAN_APPROVED]
            ),
        )
        .order_by(ExtractedInstruction.id)
    ).all()
    return [
        WarningBanner(
            instruction_id=instruction.id,
            sign_text=sign.sign_text,
            action_text=sign.action_text,
            severity_label=sign.severity_label,
        )
        for instruction, sign in rows
    ]


def _plan_overview(db: Session, patient: Patient) -> PlanOverview:
    from sqlalchemy import func

    from app.models.enums import ReviewStatus
    from app.models.ops import Review

    case = _latest_case(db, patient.id)
    pending = db.execute(
        select(func.count(Review.id)).where(
            Review.patient_id == patient.id, Review.status == ReviewStatus.OPEN
        )
    ).scalar_one()

    return PlanOverview(
        patient=PatientResponse.model_validate(patient),
        case_id=case.id if case else None,
        case_reference=case.case_reference if case else None,
        case_status=case.status.value if case else None,
        primary_diagnosis_text=case.primary_diagnosis_text if case else None,
        discharge_date=case.discharge_date if case else None,
        hospital_name=case.hospital.name if case and case.hospital else None,
        progress=task_service.plan_progress(db, patient_id=patient.id),
        warning_signs=_approved_warnings(db, patient.id),
        pending_review_count=pending,
    )


@router.get("/me", response_model=PatientResponse, summary="My patient profile")
def me(
    current: CurrentUser = Depends(require_patient), db: Session = Depends(get_db)
) -> PatientResponse:
    patient = resolve_self_patient(current, db)
    return PatientResponse.model_validate(patient)


@router.get("/me/plan", response_model=PlanOverview, summary="My plan overview")
def my_plan(
    current: CurrentUser = Depends(require_patient), db: Session = Depends(get_db)
) -> PlanOverview:
    patient = resolve_self_patient(current, db)
    return _plan_overview(db, patient)


class PatientCreateRequest(BaseModel):
    hospital_id: int
    full_name: str = Field(min_length=2, max_length=160)
    synthetic_mrn: str | None = Field(
        default=None,
        max_length=40,
        description="Optional. Must start with 'SYN-'. Generated when omitted.",
    )
    date_of_birth: date | None = None
    sex: str | None = Field(default=None, max_length=20)
    phone: str | None = Field(default=None, max_length=40)
    preferred_language: str = Field(default="en", max_length=8)
    city: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=2000)
    # Optional sign-in account for the patient portal.
    login_email: EmailAddress | None = None
    login_password: str | None = Field(default=None, min_length=10, max_length=256)


class PatientCreatedResponse(BaseModel):
    patient: PatientResponse
    login_email: str | None = None
    notice: str = (
        "This is a synthetic patient record. Do not enter real patient "
        "information into CareBridge."
    )


@router.post(
    "",
    response_model=PatientCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a synthetic patient (optionally with a portal login)",
)
def create_patient(
    payload: PatientCreateRequest,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> PatientCreatedResponse:
    assert_hospital_scope(current, payload.hospital_id)
    patient, account = patient_service.create_patient(
        db,
        hospital_id=payload.hospital_id,
        full_name=payload.full_name,
        actor_user_id=current.id,
        actor_role=current.role.value,
        synthetic_mrn=payload.synthetic_mrn,
        date_of_birth=payload.date_of_birth,
        sex=payload.sex,
        phone=payload.phone,
        preferred_language=payload.preferred_language,
        city=payload.city,
        notes=payload.notes,
        login_email=payload.login_email,
        login_password=payload.login_password,
    )
    return PatientCreatedResponse(
        patient=PatientResponse.model_validate(patient),
        login_email=account.email if account else None,
    )


@router.get("", response_model=list[PatientResponse], summary="List patients in scope")
def list_patients(
    search: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[PatientResponse]:
    stmt = select(Patient)
    if not current.is_admin:
        if not current.hospital_ids:
            return []
        stmt = stmt.where(Patient.hospital_id.in_(current.hospital_ids))
    if search and search.strip():
        term = f"%{search.strip()}%"
        stmt = stmt.where(
            Patient.full_name.ilike(term) | Patient.synthetic_mrn.ilike(term)
        )
    rows = db.execute(stmt.order_by(Patient.full_name).limit(limit)).scalars().all()
    return [PatientResponse.model_validate(p) for p in rows]


@router.get("/{patient_id}", response_model=PatientResponse, summary="Get a patient")
def get_patient(
    patient_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PatientResponse:
    # Patients may only ever read themselves; anything else reads as not found.
    assert_patient_scope(current, patient_id)
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise NotFoundError("Patient not found.")
    if current.is_hospital_authority:
        assert_hospital_scope(current, patient.hospital_id)
    return PatientResponse.model_validate(patient)


@router.get(
    "/{patient_id}/plan", response_model=PlanOverview, summary="Plan overview for a patient"
)
def patient_plan(
    patient_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlanOverview:
    assert_patient_scope(current, patient_id)
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise NotFoundError("Patient not found.")
    if current.is_hospital_authority:
        assert_hospital_scope(current, patient.hospital_id)
    return _plan_overview(db, patient)
