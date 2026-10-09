"""Human review decisions.

This module holds the only code path that can turn a flagged instruction into
an active patient task. The pipeline cannot do it, and no model output reaches
`approve` without a human user id attached.

Reviewer edits are written to `reviews.reviewer_edits` and onto the instruction
and task. The original extracted values and the evidence citation are never
modified, so the source of truth stays recoverable.
"""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.agents.coordinator import build_task_plan
from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationFailedError
from app.core.logging import get_logger
from app.models.clinical import (
    Appointment,
    DischargeCase,
    ExtractedInstruction,
    LabTest,
    Medication,
    WarningSign,
)
from app.models.enums import (
    AuditAction,
    CaseStatus,
    DateResolutionMethod,
    InstructionStatus,
    InstructionType,
    ReviewSource,
    ReviewStatus,
    TaskStatus,
)
from app.models.ops import Review
from app.models.tasks import CareTask
from app.services import audit_service, notification_service

logger = get_logger("carebridge.review")

# Fields a reviewer may correct. Anything outside this list is rejected rather
# than silently ignored, so a caller never believes an edit was applied.
EDITABLE_MEDICATION_FIELDS = {
    "dose_text",
    "route",
    "frequency_text",
    "timing_text",
    "duration_text",
    "special_note",
}
EDITABLE_APPOINTMENT_FIELDS = {"specialty_text", "clinician_text", "location_text", "purpose"}
EDITABLE_TEST_FIELDS = {"test_name", "preparation_text", "location_text"}
EDITABLE_WARNING_FIELDS = {"action_text"}
EDITABLE_COMMON_FIELDS = {"title", "patient_friendly_note"}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_review(db: Session, review_id: int) -> Review:
    review = db.execute(
        select(Review)
        .options(selectinload(Review.instruction))
        .where(Review.id == review_id)
    ).scalar_one_or_none()
    if review is None:
        raise NotFoundError("Review item not found.")
    return review


def list_reviews(
    db: Session,
    *,
    hospital_ids: list[int] | None,
    case_id: int | None = None,
    status: ReviewStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Review], int]:
    stmt = select(Review).options(selectinload(Review.instruction))
    count_stmt = select(func.count(Review.id))

    if hospital_ids is not None:
        if not hospital_ids:
            return [], 0
        stmt = stmt.where(Review.hospital_id.in_(hospital_ids))
        count_stmt = count_stmt.where(Review.hospital_id.in_(hospital_ids))
    if case_id is not None:
        stmt = stmt.where(Review.case_id == case_id)
        count_stmt = count_stmt.where(Review.case_id == case_id)
    if status is not None:
        stmt = stmt.where(Review.status == status)
        count_stmt = count_stmt.where(Review.status == status)

    total = db.execute(count_stmt).scalar_one()
    rows = list(
        db.execute(
            stmt.order_by(Review.status, Review.id.desc())
            .limit(min(limit, 200))
            .offset(max(offset, 0))
        ).scalars().all()
    )
    return rows, total


def _validate_edits(instruction: ExtractedInstruction, edits: dict[str, Any]) -> dict[str, Any]:
    allowed = set(EDITABLE_COMMON_FIELDS)
    kind = instruction.instruction_type
    if kind == InstructionType.MEDICATION:
        allowed |= EDITABLE_MEDICATION_FIELDS
    elif kind in (InstructionType.APPOINTMENT, InstructionType.REFERRAL):
        allowed |= EDITABLE_APPOINTMENT_FIELDS
    elif kind == InstructionType.TEST:
        allowed |= EDITABLE_TEST_FIELDS
    elif kind == InstructionType.WARNING_SIGN:
        allowed |= EDITABLE_WARNING_FIELDS

    unknown = sorted(set(edits) - allowed)
    if unknown:
        raise ValidationFailedError(
            "Some fields cannot be edited for this instruction type.",
            details={"rejected_fields": unknown, "editable_fields": sorted(allowed)},
        )

    cleaned: dict[str, Any] = {}
    for key, value in edits.items():
        if value is None:
            cleaned[key] = None
            continue
        text = str(value).strip()
        if not text:
            cleaned[key] = None
            continue
        if len(text) > 400:
            raise ValidationFailedError(f"Value for '{key}' is too long.")
        cleaned[key] = text
    return cleaned


def _apply_edits(
    db: Session, instruction: ExtractedInstruction, edits: dict[str, Any]
) -> None:
    """Write corrections onto the detail row; the original payload is kept."""
    payload = dict(instruction.payload or {})

    if "title" in edits and edits["title"]:
        instruction.title = str(edits["title"])[:240]

    kind = instruction.instruction_type
    if kind == InstructionType.MEDICATION:
        med = db.execute(
            select(Medication).where(Medication.instruction_id == instruction.id)
        ).scalar_one_or_none()
        for field in EDITABLE_MEDICATION_FIELDS:
            if field in edits:
                payload[field] = edits[field]
                if med is not None and hasattr(med, field):
                    setattr(med, field, edits[field])
    elif kind in (InstructionType.APPOINTMENT, InstructionType.REFERRAL):
        appt = db.execute(
            select(Appointment).where(Appointment.instruction_id == instruction.id)
        ).scalar_one_or_none()
        for field in EDITABLE_APPOINTMENT_FIELDS:
            if field in edits:
                payload[field] = edits[field]
                if appt is not None and hasattr(appt, field):
                    setattr(appt, field, edits[field])
    elif kind == InstructionType.TEST:
        test = db.execute(
            select(LabTest).where(LabTest.instruction_id == instruction.id)
        ).scalar_one_or_none()
        for field in EDITABLE_TEST_FIELDS:
            if field in edits:
                payload[field] = edits[field]
                if test is not None and hasattr(test, field):
                    setattr(test, field, edits[field])
    elif kind == InstructionType.WARNING_SIGN:
        warn = db.execute(
            select(WarningSign).where(WarningSign.instruction_id == instruction.id)
        ).scalar_one_or_none()
        for field in EDITABLE_WARNING_FIELDS:
            if field in edits:
                payload[field] = edits[field]
                if warn is not None and hasattr(warn, field):
                    setattr(warn, field, edits[field])

    instruction.payload = payload


def _regenerate_language(instruction: ExtractedInstruction) -> None:
    from app.agents.language import simplify_instruction

    try:
        result = simplify_instruction(
            instruction_type=instruction.instruction_type,
            original_text=instruction.raw_text,
            payload=instruction.payload or {},
            resolved_date_text=(
                instruction.resolved_date.strftime("%d %b %Y")
                if instruction.resolved_date
                else None
            ),
        )
        instruction.simplified_text = result.texts
        instruction.simplification_engine = result.engine
    except Exception:  # noqa: BLE001
        instruction.simplified_text = {"en": instruction.raw_text}
        instruction.simplification_engine = "original_only"


def _activate_task(
    db: Session,
    *,
    instruction: ExtractedInstruction,
    case: DischargeCase,
    reviewer_user_id: int,
) -> CareTask | None:
    """Create or activate the task for an approved instruction."""
    task = db.execute(
        select(CareTask).where(CareTask.instruction_id == instruction.id)
    ).scalars().first()

    plan = build_task_plan(
        instruction_type=instruction.instruction_type,
        title=instruction.title,
        raw_text=instruction.raw_text,
        payload=instruction.payload or {},
        resolved_date=instruction.resolved_date,
        resolved_time=instruction.resolved_time,
        reference_date=case.discharge_date,
        timezone=case.hospital.timezone if case.hospital else "Asia/Kolkata",
    )

    if plan is None:
        # Warning signs have no task; approving one publishes the banner.
        if instruction.instruction_type == InstructionType.WARNING_SIGN:
            warn = db.execute(
                select(WarningSign).where(WarningSign.instruction_id == instruction.id)
            ).scalar_one_or_none()
            if warn is not None:
                warn.is_approved = True
        return None

    if task is None:
        task = CareTask(
            case_id=case.id,
            patient_id=case.patient_id,
            instruction_id=instruction.id,
            task_type=plan.task_type,
            title=plan.title,
            description=plan.description,
            dedupe_key=plan.dedupe_key,
            timezone=case.hospital.timezone if case.hospital else "Asia/Kolkata",
            created_by_user_id=reviewer_user_id,
            created_by_agent="review_decision",
        )
        db.add(task)

    task.task_type = plan.task_type
    task.title = plan.title
    task.description = plan.description
    task.patient_friendly_text = instruction.simplified_text
    task.due_date = plan.due_date
    task.due_time = plan.due_time
    task.recurrence = plan.recurrence
    task.recurrence_start_date = plan.recurrence_start_date
    task.recurrence_end_date = plan.recurrence_end_date
    task.occurrence_slots = plan.occurrence_slots
    task.priority = plan.priority
    task.status = TaskStatus.PENDING
    task.requires_review = False
    task.is_active = True
    task.activated_at = _utcnow()
    task.activated_by_user_id = reviewer_user_id
    db.flush()
    return task


def _finalise_case_status(db: Session, case: DischargeCase) -> None:
    open_count = db.execute(
        select(func.count(Review.id)).where(
            Review.case_id == case.id, Review.status == ReviewStatus.OPEN
        )
    ).scalar_one()
    active_tasks = db.execute(
        select(func.count(CareTask.id)).where(
            CareTask.case_id == case.id, CareTask.is_active.is_(True)
        )
    ).scalar_one()

    if open_count:
        case.status = CaseStatus.NEEDS_REVIEW
    elif active_tasks:
        case.status = CaseStatus.PLAN_ACTIVE
        if case.plan_published_at is None:
            case.plan_published_at = _utcnow()
    else:
        case.status = CaseStatus.DOCUMENT_UPLOADED


def decide(
    db: Session,
    *,
    review_id: int,
    decision: ReviewStatus,
    reviewer_user_id: int,
    reviewer_role: str,
    notes: str | None = None,
    edits: dict[str, Any] | None = None,
    assigned_date: date | None = None,
    assigned_time: time | None = None,
    assigned_date_reason: str | None = None,
    clarification_request: str | None = None,
) -> Review:
    """Record a human decision and apply its consequences atomically."""
    review = get_review(db, review_id)

    if review.status != ReviewStatus.OPEN:
        raise ConflictError(
            "This review item has already been decided.",
            details={"current_status": review.status.value},
        )

    instruction = review.instruction
    case = db.get(DischargeCase, review.case_id) if review.case_id else None

    if decision in (ReviewStatus.APPROVED, ReviewStatus.EDIT_APPROVED):
        if instruction is None or case is None:
            raise ValidationFailedError(
                "This review item has no linked instruction to approve."
            )

        if decision == ReviewStatus.EDIT_APPROVED:
            if not edits:
                raise ValidationFailedError(
                    "An edit-approval must include at least one corrected field."
                )
            cleaned = _validate_edits(instruction, edits)
            _apply_edits(db, instruction, cleaned)
            review.reviewer_edits = cleaned

        # A reviewer may supply the date the document failed to state. It is
        # recorded as a human decision with a reason, never as an extraction.
        if assigned_date is not None:
            if not assigned_date_reason or not assigned_date_reason.strip():
                raise ValidationFailedError(
                    "Assigning a date requires a reason, so the plan records who "
                    "decided it and why."
                )
            instruction.resolved_date = assigned_date
            instruction.resolved_time = assigned_time
            instruction.date_resolution_method = DateResolutionMethod.EXPLICIT
            instruction.date_resolution_note = (
                f"Date assigned by reviewer: {assigned_date_reason.strip()}"
            )[:300]
            review.assigned_date = assigned_date
            review.assigned_time = assigned_time
            review.assigned_date_reason = assigned_date_reason.strip()[:400]

            detail_kind = instruction.instruction_type
            if detail_kind in (InstructionType.APPOINTMENT, InstructionType.REFERRAL):
                appt = db.execute(
                    select(Appointment).where(Appointment.instruction_id == instruction.id)
                ).scalar_one_or_none()
                if appt is not None:
                    appt.scheduled_date = assigned_date
                    appt.scheduled_time = assigned_time
            elif detail_kind == InstructionType.TEST:
                test = db.execute(
                    select(LabTest).where(LabTest.instruction_id == instruction.id)
                ).scalar_one_or_none()
                if test is not None:
                    test.due_date = assigned_date

        _regenerate_language(instruction)
        instruction.status = InstructionStatus.HUMAN_APPROVED
        instruction.requires_review = False
        task = _activate_task(
            db, instruction=instruction, case=case, reviewer_user_id=reviewer_user_id
        )
        if task is not None:
            audit_service.record(
                db,
                action=AuditAction.TASK_ACTIVATED,
                summary=f"Task '{task.title}' activated after human approval.",
                actor_user_id=reviewer_user_id,
                actor_role=reviewer_role,
                hospital_id=review.hospital_id,
                patient_id=review.patient_id,
                object_type="care_task",
                object_id=task.id,
                meta={"review_id": review.id, "decision": decision.value},
            )

    elif decision == ReviewStatus.REJECTED:
        if instruction is not None:
            instruction.status = InstructionStatus.REJECTED
            instruction.requires_review = False
            task = db.execute(
                select(CareTask).where(CareTask.instruction_id == instruction.id)
            ).scalars().first()
            if task is not None:
                task.is_active = False
                task.status = TaskStatus.CANCELLED
                task.cancelled_reason = (notes or "Rejected during clinical review.")[:300]

    elif decision == ReviewStatus.CLARIFICATION_REQUESTED:
        if not clarification_request or not clarification_request.strip():
            raise ValidationFailedError(
                "A clarification request must say what needs clarifying."
            )
        review.clarification_request = clarification_request.strip()
        # The item stays unresolved and the task stays hidden from the patient.
    else:
        raise ValidationFailedError("Unsupported review decision.")

    review.status = decision
    review.reviewer_user_id = reviewer_user_id
    review.decided_at = _utcnow()
    review.decision_notes = (notes or "")[:2000] or None

    if case is not None:
        _finalise_case_status(db, case)

    audit_service.record(
        db,
        action=AuditAction.REVIEW_DECISION,
        summary=(
            f"Review #{review.id} decided as {decision.value}"
            + (f" with {len(review.reviewer_edits or {})} field edit(s)." if review.reviewer_edits else ".")
        ),
        actor_user_id=reviewer_user_id,
        actor_role=reviewer_role,
        hospital_id=review.hospital_id,
        patient_id=review.patient_id,
        object_type="review",
        object_id=review.id,
        meta={
            "decision": decision.value,
            "reason_codes": review.reason_codes,
            "instruction_id": review.instruction_id,
            "assigned_date": assigned_date.isoformat() if assigned_date else None,
        },
    )

    if decision in (ReviewStatus.APPROVED, ReviewStatus.EDIT_APPROVED) and case is not None:
        notification_service.notify_patient_plan_published(db, case=case, task_count=1)

    db.commit()
    return review


def create_escalation(
    db: Session,
    *,
    case: DischargeCase,
    reason: str,
    reason_codes: list[str],
    source_quote: str | None = None,
    extracted_value: dict | None = None,
) -> Review:
    """Open a review item from a patient's clinical question."""
    review = Review(
        case_id=case.id,
        hospital_id=case.hospital_id,
        patient_id=case.patient_id,
        instruction_id=None,
        source=ReviewSource.ASSISTANT_ESCALATION,
        status=ReviewStatus.OPEN,
        review_reason=reason[:600],
        reason_codes=reason_codes,
        triggered_rule="assistant_clinical_escalation",
        source_evidence_quote=source_quote,
        extracted_value=extracted_value,
    )
    db.add(review)
    db.flush()
    return review
