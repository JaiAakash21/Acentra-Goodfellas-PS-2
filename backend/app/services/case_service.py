"""Case creation, document upload and hospital-scoped case queries."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.agents.ingestion import ingest
from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.core.logging import get_logger
from app.models.clinical import AgentRun, DischargeCase, DischargeDocument
from app.models.enums import AuditAction, CaseStatus, ReviewStatus
from app.models.identity import Hospital, Patient
from app.models.ops import Review
from app.models.tasks import CareTask
from app.services import audit_service

logger = get_logger("carebridge.cases")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def generate_case_reference(db: Session, hospital: Hospital) -> str:
    for _ in range(10):
        candidate = f"{hospital.code}-{secrets.token_hex(3).upper()}"
        exists = db.execute(
            select(DischargeCase.id).where(DischargeCase.case_reference == candidate)
        ).scalar_one_or_none()
        if exists is None:
            return candidate
    raise ConflictError("Could not allocate a unique case reference.")


def create_case(
    db: Session,
    *,
    patient_id: int,
    hospital_id: int,
    actor_user_id: int,
    actor_role: str,
    primary_diagnosis_text: str | None = None,
    department: str | None = None,
) -> DischargeCase:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise NotFoundError("Patient not found.")
    if patient.hospital_id != hospital_id:
        raise ValidationFailedError(
            "That patient does not belong to the selected hospital."
        )
    hospital = db.get(Hospital, hospital_id)
    if hospital is None or not hospital.is_active:
        raise NotFoundError("Hospital not found.")

    case = DischargeCase(
        case_reference=generate_case_reference(db, hospital),
        patient_id=patient_id,
        hospital_id=hospital_id,
        created_by_user_id=actor_user_id,
        status=CaseStatus.CREATED,
        primary_diagnosis_text=(primary_diagnosis_text or "")[:400] or None,
        department=(department or "")[:120] or None,
        is_synthetic=True,
    )
    db.add(case)
    db.flush()

    audit_service.record(
        db,
        action=AuditAction.CASE_CREATED,
        summary=f"Synthetic discharge case {case.case_reference} created.",
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        hospital_id=hospital_id,
        patient_id=patient_id,
        object_type="discharge_case",
        object_id=case.id,
    )
    db.commit()
    db.refresh(case)
    return case


def get_case(db: Session, case_id: int) -> DischargeCase:
    case = db.execute(
        select(DischargeCase)
        .options(
            selectinload(DischargeCase.patient),
            selectinload(DischargeCase.hospital),
            selectinload(DischargeCase.documents),
        )
        .where(DischargeCase.id == case_id)
    ).scalar_one_or_none()
    if case is None:
        raise NotFoundError("Case not found.")
    return case


def list_cases(
    db: Session,
    *,
    hospital_ids: list[int] | None,
    patient_id: int | None = None,
    status: CaseStatus | None = None,
    search: str | None = None,
    limit: int = 25,
    offset: int = 0,
) -> tuple[list[DischargeCase], int]:
    stmt = select(DischargeCase).options(
        selectinload(DischargeCase.patient), selectinload(DischargeCase.hospital)
    )
    count_stmt = select(func.count(DischargeCase.id))

    if hospital_ids is not None:
        if not hospital_ids:
            return [], 0
        stmt = stmt.where(DischargeCase.hospital_id.in_(hospital_ids))
        count_stmt = count_stmt.where(DischargeCase.hospital_id.in_(hospital_ids))
    if patient_id is not None:
        stmt = stmt.where(DischargeCase.patient_id == patient_id)
        count_stmt = count_stmt.where(DischargeCase.patient_id == patient_id)
    if status is not None:
        stmt = stmt.where(DischargeCase.status == status)
        count_stmt = count_stmt.where(DischargeCase.status == status)
    if search and search.strip():
        term = f"%{search.strip()}%"
        stmt = stmt.join(Patient, Patient.id == DischargeCase.patient_id).where(
            or_(
                DischargeCase.case_reference.ilike(term),
                Patient.full_name.ilike(term),
                Patient.synthetic_mrn.ilike(term),
            )
        )
        count_stmt = count_stmt.join(
            Patient, Patient.id == DischargeCase.patient_id
        ).where(
            or_(
                DischargeCase.case_reference.ilike(term),
                Patient.full_name.ilike(term),
                Patient.synthetic_mrn.ilike(term),
            )
        )

    total = db.execute(count_stmt).scalar_one()
    rows = list(
        db.execute(
            stmt.order_by(DischargeCase.id.desc()).limit(min(limit, 100)).offset(max(offset, 0))
        ).scalars().all()
    )
    return rows, total


def upload_document(
    db: Session,
    *,
    case: DischargeCase,
    raw_bytes: bytes,
    filename: str,
    content_type: str | None,
    actor_user_id: int,
    actor_role: str,
) -> DischargeDocument:
    ingested = ingest(
        raw_bytes=raw_bytes, original_filename=filename, declared_mime=content_type
    )

    existing = db.execute(
        select(DischargeDocument).where(
            DischargeDocument.case_id == case.id,
            DischargeDocument.content_hash == ingested.content_hash,
        )
    ).scalar_one_or_none()
    if existing is not None:
        # Same bytes, same case: reuse rather than create a duplicate run target.
        logger.info("duplicate document upload ignored")
        return existing

    document = DischargeDocument(
        case_id=case.id,
        uploaded_by_user_id=actor_user_id,
        original_filename=ingested.original_filename,
        stored_filename=ingested.stored_filename,
        mime_type=ingested.mime_type,
        size_bytes=ingested.size_bytes,
        content_hash=ingested.content_hash,
        page_count=ingested.page_count,
        extracted_text=ingested.text,
        section_map=ingested.section_map,
        text_extraction_method=ingested.extraction_method,
    )
    db.add(document)
    if case.status == CaseStatus.CREATED:
        case.status = CaseStatus.DOCUMENT_UPLOADED
    db.flush()

    audit_service.record(
        db,
        action=AuditAction.DOCUMENT_UPLOADED,
        summary=f"Discharge summary uploaded to case {case.case_reference}.",
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        hospital_id=case.hospital_id,
        patient_id=case.patient_id,
        object_type="discharge_document",
        object_id=document.id,
        meta={
            "size_bytes": document.size_bytes,
            "mime_type": document.mime_type,
            "content_hash": document.content_hash[:16],
        },
    )
    db.commit()
    db.refresh(document)
    return document


def latest_document(db: Session, case_id: int) -> DischargeDocument | None:
    return db.execute(
        select(DischargeDocument)
        .where(DischargeDocument.case_id == case_id)
        .order_by(DischargeDocument.id.desc())
    ).scalars().first()


def case_metrics(db: Session, *, hospital_ids: list[int] | None) -> dict:
    """Dashboard counters, computed from MySQL."""
    case_filter = []
    if hospital_ids is not None:
        if not hospital_ids:
            return {
                "total_cases": 0,
                "needs_review": 0,
                "plan_active": 0,
                "processing": 0,
                "failed": 0,
                "open_reviews": 0,
                "active_tasks": 0,
                "patients": 0,
            }
        case_filter.append(DischargeCase.hospital_id.in_(hospital_ids))

    def _count(*conditions):
        stmt = select(func.count(DischargeCase.id)).where(*case_filter, *conditions)
        return db.execute(stmt).scalar_one()

    open_reviews_stmt = select(func.count(Review.id)).where(Review.status == ReviewStatus.OPEN)
    if hospital_ids is not None:
        open_reviews_stmt = open_reviews_stmt.where(Review.hospital_id.in_(hospital_ids))

    tasks_stmt = (
        select(func.count(CareTask.id))
        .join(DischargeCase, DischargeCase.id == CareTask.case_id)
        .where(CareTask.is_active.is_(True), *case_filter)
    )
    patients_stmt = select(func.count(func.distinct(DischargeCase.patient_id))).where(*case_filter)

    return {
        "total_cases": _count(),
        "needs_review": _count(DischargeCase.status == CaseStatus.NEEDS_REVIEW),
        "plan_active": _count(DischargeCase.status == CaseStatus.PLAN_ACTIVE),
        "processing": _count(DischargeCase.status == CaseStatus.PROCESSING),
        "failed": _count(DischargeCase.status == CaseStatus.FAILED),
        "open_reviews": db.execute(open_reviews_stmt).scalar_one(),
        "active_tasks": db.execute(tasks_stmt).scalar_one(),
        "patients": db.execute(patients_stmt).scalar_one(),
    }
