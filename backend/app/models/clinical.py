"""Discharge cases, documents, agent runs, extracted instructions and evidence.

Source evidence is immutable by policy: `discharge_documents.extracted_text` and
`evidence_citations` rows are written once by the pipeline and never edited by a
reviewer. Reviewer corrections live on the instruction/task, so the original
wording is always recoverable.
"""

from __future__ import annotations

from datetime import date, datetime, time
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import (
    CaseStatus,
    DateResolutionMethod,
    ErrorCategory,
    EvidenceValidation,
    InstructionStatus,
    InstructionType,
    RunStage,
    RunStatus,
)

if TYPE_CHECKING:
    from app.models.identity import Hospital, Patient, User
    from app.models.ops import Review
    from app.models.tasks import CareTask


class DischargeCase(Base, TimestampMixin):
    __tablename__ = "discharge_cases"
    __table_args__ = (
        Index("ix_case_hospital_status", "hospital_id", "status"),
        Index("ix_case_patient_status", "patient_id", "status"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_reference: Mapped[str] = mapped_column(String(40), nullable=False, unique=True, index=True)
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    hospital_id: Mapped[int] = mapped_column(
        ForeignKey("hospitals.id", ondelete="RESTRICT"), nullable=False
    )
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[CaseStatus] = mapped_column(
        Enum(CaseStatus, native_enum=False, length=32), nullable=False, default=CaseStatus.CREATED
    )
    # Clinical facts: only ever copied from the document. NULL when not stated.
    primary_diagnosis_text: Mapped[str | None] = mapped_column(String(400), nullable=True)
    admission_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    discharge_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    discharge_date_source: Mapped[str | None] = mapped_column(String(300), nullable=True)
    attending_clinician_text: Mapped[str | None] = mapped_column(String(200), nullable=True)
    department: Mapped[str | None] = mapped_column(String(120), nullable=True)
    plan_published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    patient: Mapped["Patient"] = relationship(back_populates="cases")
    hospital: Mapped["Hospital"] = relationship()
    documents: Mapped[list["DischargeDocument"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    runs: Mapped[list["AgentRun"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    instructions: Mapped[list["ExtractedInstruction"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    tasks: Mapped[list["CareTask"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )


class DischargeDocument(Base, TimestampMixin):
    """The uploaded summary. Content is untrusted input, stored verbatim."""

    __tablename__ = "discharge_documents"
    __table_args__ = (
        UniqueConstraint("case_id", "content_hash", name="uq_document_case_hash"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    uploaded_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    extracted_text: Mapped[str] = mapped_column(Text(length=16_777_215), nullable=False)
    # [{"page": 1, "section": "MEDICATIONS", "start": 0, "end": 420}, ...]
    section_map: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    text_extraction_method: Mapped[str] = mapped_column(String(40), nullable=False, default="plain")

    case: Mapped["DischargeCase"] = relationship(back_populates="documents")


class AgentRun(Base, TimestampMixin):
    """One execution of the LangGraph pipeline over one document."""

    __tablename__ = "agent_runs"
    __table_args__ = (
        Index("ix_run_case_status", "case_id", "status"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_uid: Mapped[str] = mapped_column(String(40), nullable=False, unique=True, index=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[int | None] = mapped_column(
        ForeignKey("discharge_documents.id", ondelete="SET NULL"), nullable=True
    )
    started_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[RunStatus] = mapped_column(
        Enum(RunStatus, native_enum=False, length=32), nullable=False, default=RunStatus.PENDING
    )
    stage: Mapped[RunStage] = mapped_column(
        Enum(RunStage, native_enum=False, length=32), nullable=False, default=RunStage.QUEUED
    )
    error_category: Mapped[ErrorCategory] = mapped_column(
        Enum(ErrorCategory, native_enum=False, length=40), nullable=False, default=ErrorCategory.NONE
    )
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    extraction_engine: Mapped[str] = mapped_column(String(24), nullable=False, default="gemini")
    model_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    instructions_extracted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    instructions_safe: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    instructions_flagged: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tasks_created: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    stage_history: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)

    case: Mapped["DischargeCase"] = relationship(back_populates="runs")
    document: Mapped["DischargeDocument | None"] = relationship()


class ExtractedInstruction(Base, TimestampMixin):
    """A single instruction lifted from the summary, before it becomes a task."""

    __tablename__ = "extracted_instructions"
    __table_args__ = (
        Index("ix_instruction_case_status", "case_id", "status"),
        Index("ix_instruction_run", "agent_run_id"),
        UniqueConstraint("agent_run_id", "dedupe_key", name="uq_instruction_run_dedupe"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="CASCADE"), nullable=False
    )
    agent_run_id: Mapped[int] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[int | None] = mapped_column(
        ForeignKey("discharge_documents.id", ondelete="SET NULL"), nullable=True
    )
    instruction_type: Mapped[InstructionType] = mapped_column(
        Enum(InstructionType, native_enum=False, length=32), nullable=False
    )
    status: Mapped[InstructionStatus] = mapped_column(
        Enum(InstructionStatus, native_enum=False, length=32),
        nullable=False,
        default=InstructionStatus.EXTRACTED,
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    # Verbatim-derived description. Never a model's clinical interpretation.
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(100), nullable=False)
    model_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Structured detail, type-specific. Missing values stay NULL inside.
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    # Date resolution outcome
    resolved_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    resolved_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    original_date_text: Mapped[str | None] = mapped_column(String(200), nullable=True)
    date_resolution_method: Mapped[DateResolutionMethod] = mapped_column(
        Enum(DateResolutionMethod, native_enum=False, length=40),
        nullable=False,
        default=DateResolutionMethod.UNRESOLVED,
    )
    date_resolution_note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    requires_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    review_reason: Mapped[str | None] = mapped_column(String(600), nullable=True)
    review_reason_codes: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    # Patient-friendly rewrites keyed by language code; original always kept.
    simplified_text: Mapped[dict[str, str] | None] = mapped_column(JSON, nullable=True)
    simplification_engine: Mapped[str | None] = mapped_column(String(24), nullable=True)
    section_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)

    case: Mapped["DischargeCase"] = relationship(back_populates="instructions")
    run: Mapped["AgentRun"] = relationship()
    evidence: Mapped[list["EvidenceCitation"]] = relationship(
        back_populates="instruction", cascade="all, delete-orphan"
    )
    reviews: Mapped[list["Review"]] = relationship(back_populates="instruction")
    tasks: Mapped[list["CareTask"]] = relationship(back_populates="instruction")
    medication: Mapped["Medication | None"] = relationship(
        back_populates="instruction", uselist=False, cascade="all, delete-orphan"
    )
    appointment: Mapped["Appointment | None"] = relationship(
        back_populates="instruction", uselist=False, cascade="all, delete-orphan"
    )
    test: Mapped["LabTest | None"] = relationship(
        back_populates="instruction", uselist=False, cascade="all, delete-orphan"
    )
    warning_sign: Mapped["WarningSign | None"] = relationship(
        back_populates="instruction", uselist=False, cascade="all, delete-orphan"
    )


class EvidenceCitation(Base, TimestampMixin):
    """Immutable link from an instruction back to exact source wording."""

    __tablename__ = "evidence_citations"
    __table_args__ = (
        Index("ix_evidence_instruction", "instruction_id"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instruction_id: Mapped[int] = mapped_column(
        ForeignKey("extracted_instructions.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[int] = mapped_column(
        ForeignKey("discharge_documents.id", ondelete="CASCADE"), nullable=False
    )
    quote: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    validation_status: Mapped[EvidenceValidation] = mapped_column(
        Enum(EvidenceValidation, native_enum=False, length=32),
        nullable=False,
        default=EvidenceValidation.NOT_CHECKED,
    )
    validation_note: Mapped[str | None] = mapped_column(String(300), nullable=True)

    instruction: Mapped["ExtractedInstruction"] = relationship(back_populates="evidence")
    document: Mapped["DischargeDocument"] = relationship()


class Medication(Base, TimestampMixin):
    """Explicitly stated medication detail. Anything unstated stays NULL."""

    __tablename__ = "medications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instruction_id: Mapped[int] = mapped_column(
        ForeignKey("extracted_instructions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    case_id: Mapped[int] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    drug_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dose_text: Mapped[str | None] = mapped_column(String(120), nullable=True)
    dose_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    dose_unit: Mapped[str | None] = mapped_column(String(40), nullable=True)
    route: Mapped[str | None] = mapped_column(String(60), nullable=True)
    frequency_text: Mapped[str | None] = mapped_column(String(120), nullable=True)
    times_per_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    timing_text: Mapped[str | None] = mapped_column(String(160), nullable=True)
    duration_text: Mapped[str | None] = mapped_column(String(120), nullable=True)
    duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_stop_instruction: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    special_note: Mapped[str | None] = mapped_column(String(300), nullable=True)

    instruction: Mapped["ExtractedInstruction"] = relationship(back_populates="medication")


class Appointment(Base, TimestampMixin):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instruction_id: Mapped[int] = mapped_column(
        ForeignKey("extracted_instructions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    case_id: Mapped[int] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    purpose: Mapped[str] = mapped_column(String(240), nullable=False)
    specialty_text: Mapped[str | None] = mapped_column(String(120), nullable=True)
    clinician_text: Mapped[str | None] = mapped_column(String(160), nullable=True)
    location_text: Mapped[str | None] = mapped_column(String(240), nullable=True)
    scheduled_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    scheduled_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    original_date_text: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_referral: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    instruction: Mapped["ExtractedInstruction"] = relationship(back_populates="appointment")


class LabTest(Base, TimestampMixin):
    __tablename__ = "tests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instruction_id: Mapped[int] = mapped_column(
        ForeignKey("extracted_instructions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    case_id: Mapped[int] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    test_name: Mapped[str] = mapped_column(String(200), nullable=False)
    normalized_code: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    preparation_text: Mapped[str | None] = mapped_column(String(300), nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    original_date_text: Mapped[str | None] = mapped_column(String(200), nullable=True)
    location_text: Mapped[str | None] = mapped_column(String(240), nullable=True)

    instruction: Mapped["ExtractedInstruction"] = relationship(back_populates="test")


class WarningSign(Base, TimestampMixin):
    """Emergency wording copied verbatim; never paraphrased into advice."""

    __tablename__ = "warning_signs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instruction_id: Mapped[int] = mapped_column(
        ForeignKey("extracted_instructions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    case_id: Mapped[int] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sign_text: Mapped[str] = mapped_column(Text, nullable=False)
    action_text: Mapped[str | None] = mapped_column(String(400), nullable=True)
    severity_label: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    instruction: Mapped["ExtractedInstruction"] = relationship(back_populates="warning_sign")
