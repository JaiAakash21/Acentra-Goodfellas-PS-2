"""Care tasks and self-reported completions.

A task is only visible to a patient when `is_active` is true, which happens
only after the deterministic safety gate passed the instruction or a human
reviewer approved it.

Recurring tasks are not duplicated per day. One task row carries a recurrence
rule and date window; individual days are addressed through a derived
`occurrence_key` (YYYY-MM-DD + slot index) that completions are recorded
against. A unique constraint on (task_id, occurrence_key) prevents double
completion without needing a row per occurrence.
"""

from __future__ import annotations

from datetime import date, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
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
from app.models.enums import RecurrenceRule, TaskPriority, TaskStatus, TaskType

if TYPE_CHECKING:
    from app.models.clinical import DischargeCase, ExtractedInstruction
    from app.models.identity import Patient, User


class CareTask(Base, TimestampMixin):
    __tablename__ = "care_tasks"
    __table_args__ = (
        Index("ix_task_patient_active", "patient_id", "is_active"),
        Index("ix_task_case_status", "case_id", "status"),
        Index("ix_task_due", "due_date"),
        Index("ix_task_window", "recurrence_start_date", "recurrence_end_date"),
        UniqueConstraint("case_id", "dedupe_key", name="uq_task_case_dedupe"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="CASCADE"), nullable=False
    )
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    instruction_id: Mapped[int | None] = mapped_column(
        ForeignKey("extracted_instructions.id", ondelete="SET NULL"), nullable=True
    )
    task_type: Mapped[TaskType] = mapped_column(
        Enum(TaskType, native_enum=False, length=32), nullable=False
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    # Description is derived strictly from source wording.
    description: Mapped[str] = mapped_column(Text, nullable=False)
    patient_friendly_text: Mapped[dict[str, str] | None] = mapped_column(JSON, nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(100), nullable=False)

    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    recurrence: Mapped[RecurrenceRule] = mapped_column(
        Enum(RecurrenceRule, native_enum=False, length=32),
        nullable=False,
        default=RecurrenceRule.NONE,
    )
    recurrence_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    recurrence_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    # ["08:00", "20:00"] — only when the summary states timing.
    occurrence_slots: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    priority: Mapped[TaskPriority] = mapped_column(
        Enum(TaskPriority, native_enum=False, length=16),
        nullable=False,
        default=TaskPriority.NORMAL,
    )
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus, native_enum=False, length=32), nullable=False, default=TaskStatus.PENDING
    )
    requires_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # Only active tasks are ever returned to a PATIENT.
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    activated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    activated_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_by_agent: Mapped[str | None] = mapped_column(String(60), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    cancelled_reason: Mapped[str | None] = mapped_column(String(300), nullable=True)

    case: Mapped["DischargeCase"] = relationship(back_populates="tasks")
    patient: Mapped["Patient"] = relationship(back_populates="tasks")
    instruction: Mapped["ExtractedInstruction | None"] = relationship(back_populates="tasks")
    completions: Mapped[list["TaskCompletion"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )

    @property
    def is_recurring(self) -> bool:
        return self.recurrence != RecurrenceRule.NONE


class TaskCompletion(Base, TimestampMixin):
    """Self-reported completion of one occurrence. Never a clinical record."""

    __tablename__ = "task_completions"
    __table_args__ = (
        UniqueConstraint("task_id", "occurrence_key", name="uq_completion_task_occurrence"),
        Index("ix_completion_patient_date", "patient_id", "occurrence_date"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(
        ForeignKey("care_tasks.id", ondelete="CASCADE"), nullable=False
    )
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    # "2026-10-09_0" — date plus slot index within that date (URL-safe).
    occurrence_key: Mapped[str] = mapped_column(String(32), nullable=False)
    occurrence_date: Mapped[date] = mapped_column(Date, nullable=False)
    occurrence_slot: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    scheduled_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    completed_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="PATIENT_SELF_REPORT")
    note: Mapped[str | None] = mapped_column(String(300), nullable=True)

    task: Mapped["CareTask"] = relationship(back_populates="completions")
