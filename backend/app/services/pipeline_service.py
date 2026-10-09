"""Runs the agent pipeline and persists its output in one transaction.

Idempotency: a run is keyed on (case, document content hash). Re-running over
the same document reuses the existing completed run rather than duplicating
instructions, reviews or tasks.

Activation rule enforced here and nowhere else: a task is written with
`is_active=True` only when the deterministic gate marked the instruction safe.
Everything flagged becomes an inactive task plus an open review row, and only
`review_service` can activate it.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.coordinator import build_task_plan
from app.agents.graph import run_pipeline
from app.agents.state import InstructionDraft, initial_state
from app.core.config import get_settings
from app.core.errors import ConflictError, NotFoundError, PipelineError
from app.core.logging import get_logger
from app.models.clinical import (
    AgentRun,
    Appointment,
    DischargeCase,
    DischargeDocument,
    EvidenceCitation,
    ExtractedInstruction,
    LabTest,
    Medication,
    WarningSign,
)
from app.models.enums import (
    AuditAction,
    CaseStatus,
    DateResolutionMethod,
    ErrorCategory,
    EvidenceValidation,
    InstructionStatus,
    InstructionType,
    NotificationType,
    ReviewSource,
    ReviewStatus,
    RunStage,
    RunStatus,
    TaskStatus,
)
from app.models.identity import Patient
from app.models.ops import Review
from app.models.tasks import CareTask
from app.services import audit_service, notification_service

logger = get_logger("carebridge.pipeline_service")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _parse_date_method(value: str) -> DateResolutionMethod:
    try:
        return DateResolutionMethod(value)
    except ValueError:
        return DateResolutionMethod.UNRESOLVED


def _parse_evidence_status(value: str) -> EvidenceValidation:
    try:
        return EvidenceValidation(value)
    except ValueError:
        return EvidenceValidation.NOT_CHECKED


def find_reusable_run(
    db: Session, *, case_id: int, document_id: int
) -> AgentRun | None:
    """A completed run over the same document is reused rather than repeated."""
    return db.execute(
        select(AgentRun)
        .where(
            AgentRun.case_id == case_id,
            AgentRun.document_id == document_id,
            AgentRun.status.in_(
                [RunStatus.COMPLETED, RunStatus.COMPLETED_WITH_REVIEW]
            ),
        )
        .order_by(AgentRun.id.desc())
    ).scalars().first()


def _persist_detail(
    db: Session, instruction: ExtractedInstruction, draft: InstructionDraft, case_id: int
) -> None:
    """Write the type-specific row. Unstated fields stay NULL."""
    payload = draft.payload
    kind = instruction.instruction_type

    if kind == InstructionType.MEDICATION:
        db.add(
            Medication(
                instruction_id=instruction.id,
                case_id=case_id,
                drug_name=payload.get("drug_name") or instruction.title[:200],
                dose_text=payload.get("dose_text"),
                route=payload.get("route"),
                frequency_text=payload.get("frequency_text"),
                timing_text=payload.get("timing_text"),
                duration_text=payload.get("duration_text"),
                start_date=draft.resolved_date,
                is_stop_instruction=bool(payload.get("is_stop_instruction")),
                special_note=payload.get("special_note"),
            )
        )
    elif kind in (InstructionType.APPOINTMENT, InstructionType.REFERRAL):
        db.add(
            Appointment(
                instruction_id=instruction.id,
                case_id=case_id,
                purpose=(payload.get("purpose") or instruction.title)[:240],
                specialty_text=payload.get("specialty_text"),
                clinician_text=payload.get("clinician_text"),
                location_text=payload.get("location_text"),
                scheduled_date=draft.resolved_date,
                scheduled_time=draft.resolved_time,
                original_date_text=draft.original_date_text,
                is_referral=bool(payload.get("is_referral"))
                or kind == InstructionType.REFERRAL,
            )
        )
    elif kind == InstructionType.TEST:
        db.add(
            LabTest(
                instruction_id=instruction.id,
                case_id=case_id,
                test_name=(payload.get("test_name") or instruction.title)[:200],
                preparation_text=payload.get("preparation_text"),
                due_date=draft.resolved_date,
                original_date_text=draft.original_date_text,
                location_text=payload.get("location_text"),
            )
        )
    elif kind == InstructionType.WARNING_SIGN:
        db.add(
            WarningSign(
                instruction_id=instruction.id,
                case_id=case_id,
                sign_text=payload.get("sign_text") or instruction.raw_text,
                action_text=payload.get("action_text"),
                # Warning banners are only shown once the item is safe/approved.
                is_approved=draft.is_safe,
            )
        )


def _create_task(
    db: Session,
    *,
    case: DischargeCase,
    instruction: ExtractedInstruction,
    draft: InstructionDraft,
    reference_date,
    timezone_name: str,
    activate: bool,
    actor_user_id: int | None,
) -> CareTask | None:
    plan = build_task_plan(
        instruction_type=instruction.instruction_type,
        title=instruction.title,
        raw_text=instruction.raw_text,
        payload=draft.payload,
        resolved_date=draft.resolved_date,
        resolved_time=draft.resolved_time,
        reference_date=reference_date,
        timezone=timezone_name,
    )
    if plan is None:
        return None

    existing = db.execute(
        select(CareTask).where(
            CareTask.case_id == case.id, CareTask.dedupe_key == plan.dedupe_key
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    task = CareTask(
        case_id=case.id,
        patient_id=case.patient_id,
        instruction_id=instruction.id,
        task_type=plan.task_type,
        title=plan.title,
        description=plan.description,
        patient_friendly_text=draft.simplified or None,
        dedupe_key=plan.dedupe_key,
        due_date=plan.due_date,
        due_time=plan.due_time,
        timezone=timezone_name,
        recurrence=plan.recurrence,
        recurrence_start_date=plan.recurrence_start_date,
        recurrence_end_date=plan.recurrence_end_date,
        occurrence_slots=plan.occurrence_slots,
        priority=plan.priority,
        status=TaskStatus.PENDING if activate else TaskStatus.NEEDS_REVIEW,
        requires_review=not activate,
        is_active=activate,
        activated_at=_utcnow() if activate else None,
        activated_by_user_id=None,
        created_by_user_id=actor_user_id,
        created_by_agent="task_coordinator",
    )
    db.add(task)
    db.flush()
    return task


def execute_pipeline(
    db: Session,
    *,
    case: DischargeCase,
    document: DischargeDocument,
    actor_user_id: int | None,
    actor_role: str | None = None,
    idempotency_key: str | None = None,
    force: bool = False,
) -> AgentRun:
    """Run the graph over one document and persist everything atomically."""
    settings = get_settings()

    if not force:
        reusable = find_reusable_run(db, case_id=case.id, document_id=document.id)
        if reusable is not None:
            logger.info(
                "reusing completed run",
                extra={"event": "pipeline_idempotent", "run_id": reusable.id},
            )
            return reusable

    in_flight = db.execute(
        select(AgentRun).where(
            AgentRun.case_id == case.id,
            AgentRun.status.in_([RunStatus.PENDING, RunStatus.RUNNING]),
        )
    ).scalars().first()
    if in_flight is not None:
        raise ConflictError(
            "A pipeline run for this case is already in progress.",
            details={"run_id": in_flight.id},
        )

    engine = settings.effective_extraction_engine
    run = AgentRun(
        run_uid=secrets.token_urlsafe(12),
        case_id=case.id,
        document_id=document.id,
        started_by_user_id=actor_user_id,
        status=RunStatus.RUNNING,
        stage=RunStage.QUEUED,
        extraction_engine=engine,
        started_at=_utcnow(),
        idempotency_key=idempotency_key,
    )
    db.add(run)
    case.status = CaseStatus.PROCESSING
    db.flush()

    audit_service.record(
        db,
        action=AuditAction.PIPELINE_STARTED,
        summary=f"Pipeline started using the {engine} extraction engine.",
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        hospital_id=case.hospital_id,
        patient_id=case.patient_id,
        object_type="agent_run",
        object_id=run.id,
        meta={"case_id": case.id, "document_id": document.id, "engine": engine},
    )
    db.commit()

    patient = db.get(Patient, case.patient_id)
    tz_name = patient.timezone if patient else settings.default_timezone

    state = initial_state(
        run_id=run.id,
        run_uid=run.run_uid,
        case_id=case.id,
        patient_id=case.patient_id,
        hospital_id=case.hospital_id,
        document_id=document.id,
        document_text=document.extracted_text,
        section_map=document.section_map or [],
        timezone=tz_name,
        engine=engine,
    )

    try:
        final = run_pipeline(state)
    except Exception as exc:  # noqa: BLE001
        logger.error("pipeline crashed", exc_info=exc)
        run.status = RunStatus.FAILED
        run.stage = RunStage.FAILED
        run.error_category = ErrorCategory.INTERNAL
        run.error_message = f"Pipeline aborted: {type(exc).__name__}"
        run.finished_at = _utcnow()
        case.status = CaseStatus.FAILED
        audit_service.record(
            db,
            action=AuditAction.PIPELINE_FAILED,
            summary="Pipeline aborted with an internal error. No tasks were created.",
            actor_user_id=actor_user_id,
            hospital_id=case.hospital_id,
            patient_id=case.patient_id,
            object_type="agent_run",
            object_id=run.id,
            success=False,
        )
        db.commit()
        raise PipelineError(
            "The pipeline could not complete. No follow-up tasks were created."
        )

    run.stage = RunStage(final.get("stage", RunStage.FAILED.value))
    run.attempt_count = final.get("attempt_count", 0)
    run.model_name = final.get("model_name")
    run.stage_history = final.get("stage_history")
    run.finished_at = final.get("finished_at") or _utcnow()

    if final.get("status") == RunStatus.FAILED.value:
        run.status = RunStatus.FAILED
        run.error_category = ErrorCategory(
            final.get("error_category", ErrorCategory.INTERNAL.value)
        )
        run.error_message = final.get("error_message")
        case.status = CaseStatus.FAILED
        audit_service.record(
            db,
            action=AuditAction.PIPELINE_FAILED,
            summary=(
                f"Pipeline stopped safely ({run.error_category.value}). "
                "No instructions or tasks were created."
            ),
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            hospital_id=case.hospital_id,
            patient_id=case.patient_id,
            object_type="agent_run",
            object_id=run.id,
            success=False,
        )
        db.commit()
        return run

    # --- Persist a successful run -----------------------------------------
    facts = final.get("document_facts") or {}
    if facts.get("primary_diagnosis_text") and not case.primary_diagnosis_text:
        case.primary_diagnosis_text = facts["primary_diagnosis_text"][:400]
    if facts.get("discharge_date") and not case.discharge_date:
        case.discharge_date = facts["discharge_date"]
        case.discharge_date_source = (facts.get("discharge_date_text") or "")[:300] or None
    if facts.get("admission_date") and not case.admission_date:
        case.admission_date = facts["admission_date"]
    if facts.get("attending_clinician_text") and not case.attending_clinician_text:
        case.attending_clinician_text = facts["attending_clinician_text"][:200]
    if facts.get("department") and not case.department:
        case.department = facts["department"][:120]

    reference_date = final.get("reference_date") or case.discharge_date
    drafts: list[InstructionDraft] = final.get("drafts") or []

    tasks_created = 0
    reviews_created = 0

    for draft in drafts:
        item = draft.item
        instruction = ExtractedInstruction(
            case_id=case.id,
            agent_run_id=run.id,
            document_id=document.id,
            instruction_type=InstructionType(item.instruction_type),
            status=(
                InstructionStatus.VALIDATED_SAFE
                if draft.is_safe
                else InstructionStatus.NEEDS_REVIEW
            ),
            title=item.title[:240],
            raw_text=item.raw_text,
            dedupe_key=draft.dedupe_key or secrets.token_hex(8),
            model_confidence=item.confidence,
            payload=draft.payload,
            resolved_date=draft.resolved_date,
            resolved_time=draft.resolved_time,
            original_date_text=draft.original_date_text,
            date_resolution_method=_parse_date_method(draft.date_method),
            date_resolution_note=(draft.date_note or "")[:300] or None,
            requires_review=not draft.is_safe,
            review_reason=(draft.review_reason or "")[:600] or None,
            review_reason_codes=draft.reason_codes or None,
            simplified_text=draft.simplified or None,
            simplification_engine=draft.simplification_engine,
            section_label=(draft.section_label or "")[:120] or None,
            page_number=draft.page_number,
        )
        db.add(instruction)
        db.flush()

        db.add(
            EvidenceCitation(
                instruction_id=instruction.id,
                document_id=document.id,
                quote=item.evidence.quote,
                page_number=draft.page_number,
                section_label=(draft.section_label or "")[:120] or None,
                char_start=draft.evidence_span[0] if draft.evidence_span else None,
                char_end=draft.evidence_span[1] if draft.evidence_span else None,
                validation_status=_parse_evidence_status(draft.evidence_status),
                validation_note=(draft.evidence_note or "")[:300] or None,
            )
        )

        _persist_detail(db, instruction, draft, case.id)

        task = _create_task(
            db,
            case=case,
            instruction=instruction,
            draft=draft,
            reference_date=reference_date,
            timezone_name=tz_name,
            activate=draft.is_safe,
            actor_user_id=actor_user_id,
        )
        if task is not None and draft.is_safe:
            tasks_created += 1

        if not draft.is_safe:
            db.add(
                Review(
                    case_id=case.id,
                    hospital_id=case.hospital_id,
                    patient_id=case.patient_id,
                    instruction_id=instruction.id,
                    agent_run_id=run.id,
                    source=ReviewSource.SAFETY_GATE,
                    status=ReviewStatus.OPEN,
                    review_reason=draft.review_reason
                    or "Flagged by the safety gate for human review.",
                    reason_codes=draft.reason_codes or [],
                    triggered_rule=draft.triggered_rule,
                    source_evidence_quote=item.evidence.quote,
                    extracted_value=draft.payload or None,
                )
            )
            reviews_created += 1

    run.status = RunStatus(final.get("status", RunStatus.COMPLETED.value))
    run.instructions_extracted = final.get("instructions_extracted", 0)
    run.instructions_safe = final.get("instructions_safe", 0)
    run.instructions_flagged = final.get("instructions_flagged", 0)
    run.tasks_created = tasks_created
    run.error_category = ErrorCategory.NONE

    case.status = (
        CaseStatus.NEEDS_REVIEW if reviews_created else CaseStatus.PLAN_ACTIVE
    )
    if tasks_created and case.plan_published_at is None:
        case.plan_published_at = _utcnow()

    audit_service.record(
        db,
        action=AuditAction.PIPELINE_COMPLETED,
        summary=(
            f"Pipeline completed: {run.instructions_extracted} instructions "
            f"({run.instructions_safe} auto-validated, {run.instructions_flagged} "
            f"sent to review), {tasks_created} tasks activated."
        ),
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        hospital_id=case.hospital_id,
        patient_id=case.patient_id,
        object_type="agent_run",
        object_id=run.id,
        meta={
            "headings_filtered": final.get("headings_filtered", 0),
            "reviews_created": reviews_created,
            "engine": engine,
        },
    )

    if tasks_created:
        notification_service.notify_patient_plan_published(
            db, case=case, task_count=tasks_created
        )
    if reviews_created:
        notification_service.notify_hospital_review_queue(
            db, case=case, review_count=reviews_created
        )

    db.commit()
    logger.info(
        "pipeline complete",
        extra={"event": "pipeline_done", "run_id": run.id, "status": run.status.value},
    )
    return run


def get_run(db: Session, run_id: int) -> AgentRun:
    run = db.get(AgentRun, run_id)
    if run is None:
        raise NotFoundError("Pipeline run not found.")
    return run


def run_progress(run: AgentRun) -> dict:
    """Real stage progress, derived from persisted state only."""
    order = [
        RunStage.QUEUED,
        RunStage.INGEST,
        RunStage.EXTRACT,
        RunStage.VALIDATE,
        RunStage.SAFETY_GATE,
        RunStage.COORDINATE,
        RunStage.LANGUAGE,
        RunStage.DONE,
    ]
    labels = {
        RunStage.QUEUED: "Queued",
        RunStage.INGEST: "Reading the document",
        RunStage.EXTRACT: "Extracting instructions",
        RunStage.VALIDATE: "Validating structure",
        RunStage.SAFETY_GATE: "Safety and evidence checks",
        RunStage.COORDINATE: "Building tasks and timeline",
        RunStage.LANGUAGE: "Writing patient-friendly text",
        RunStage.DONE: "Finished",
    }
    if run.stage == RunStage.FAILED:
        reached = -1
    else:
        reached = order.index(run.stage) if run.stage in order else 0

    return {
        "stages": [
            {
                "key": stage.value,
                "label": labels[stage],
                "state": (
                    "failed"
                    if run.stage == RunStage.FAILED and idx == 0
                    else "done"
                    if reached >= 0 and idx <= reached
                    else "pending"
                ),
            }
            for idx, stage in enumerate(order)
        ],
        "percent": 0 if reached < 0 else int(((reached + 1) / len(order)) * 100),
    }
