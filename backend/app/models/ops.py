"""Reviews, audit log, notifications, chatbot sessions and idempotency keys."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import TYPE_CHECKING, Any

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
from app.models.enums import (
    AuditAction,
    ChatResponseCategory,
    ChatRole,
    DeliveryChannel,
    DeliveryStatus,
    NotificationType,
    ReviewSource,
    ReviewStatus,
)

if TYPE_CHECKING:
    from app.models.clinical import ExtractedInstruction


class Review(Base, TimestampMixin):
    """A human-review item. Only a human may resolve one."""

    __tablename__ = "reviews"
    __table_args__ = (
        Index("ix_review_hospital_status", "hospital_id", "status"),
        Index("ix_review_case_status", "case_id", "status"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[int | None] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="CASCADE"), nullable=True
    )
    hospital_id: Mapped[int] = mapped_column(
        ForeignKey("hospitals.id", ondelete="RESTRICT"), nullable=False
    )
    patient_id: Mapped[int | None] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"), nullable=True
    )
    instruction_id: Mapped[int | None] = mapped_column(
        ForeignKey("extracted_instructions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    agent_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="SET NULL"), nullable=True
    )
    source: Mapped[ReviewSource] = mapped_column(
        Enum(ReviewSource, native_enum=False, length=40),
        nullable=False,
        default=ReviewSource.SAFETY_GATE,
    )
    status: Mapped[ReviewStatus] = mapped_column(
        Enum(ReviewStatus, native_enum=False, length=40), nullable=False, default=ReviewStatus.OPEN
    )
    # Human-readable, plus machine codes for testing and metrics.
    review_reason: Mapped[str] = mapped_column(String(600), nullable=False)
    reason_codes: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    triggered_rule: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source_evidence_quote: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_value: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    reviewer_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    decision_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    # What the reviewer changed, if anything. Original stays on the instruction.
    reviewer_edits: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    assigned_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    assigned_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    assigned_date_reason: Mapped[str | None] = mapped_column(String(400), nullable=True)
    clarification_request: Mapped[str | None] = mapped_column(Text, nullable=True)

    instruction: Mapped["ExtractedInstruction | None"] = relationship(back_populates="reviews")


class AuditLog(Base):
    """Append-only from application code. No update/delete paths exist."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_action_time", "action", "created_at"),
        Index("ix_audit_actor_time", "actor_user_id", "created_at"),
        Index("ix_audit_object", "object_type", "object_id"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    action: Mapped[AuditAction] = mapped_column(
        Enum(AuditAction, native_enum=False, length=48), nullable=False
    )
    actor_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    actor_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    actor_label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    hospital_id: Mapped[int | None] = mapped_column(
        ForeignKey("hospitals.id", ondelete="SET NULL"), nullable=True
    )
    patient_id: Mapped[int | None] = mapped_column(
        ForeignKey("patients.id", ondelete="SET NULL"), nullable=True
    )
    object_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    object_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    # Minimised metadata. Never raw clinical text, never secrets.
    meta: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notification_user_read", "user_id", "read_at"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    patient_id: Mapped[int | None] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"), nullable=True
    )
    case_id: Mapped[int | None] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="CASCADE"), nullable=True
    )
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("care_tasks.id", ondelete="CASCADE"), nullable=True
    )
    notification_type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, native_enum=False, length=40), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    # Body may only repeat approved plan content.
    body: Mapped[str] = mapped_column(Text, nullable=False)
    channel: Mapped[DeliveryChannel] = mapped_column(
        Enum(DeliveryChannel, native_enum=False, length=20),
        nullable=False,
        default=DeliveryChannel.IN_APP,
    )
    delivery_status: Mapped[DeliveryStatus] = mapped_column(
        Enum(DeliveryStatus, native_enum=False, length=20),
        nullable=False,
        default=DeliveryStatus.NOT_SENT,
    )
    delivery_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    delivery_error: Mapped[str | None] = mapped_column(String(300), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class ChatbotSession(Base, TimestampMixin):
    __tablename__ = "chatbot_sessions"
    __table_args__ = (
        Index("ix_chat_session_patient", "patient_id", "created_at"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_uid: Mapped[str] = mapped_column(String(40), nullable=False, unique=True, index=True)
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    case_id: Mapped[int | None] = mapped_column(
        ForeignKey("discharge_cases.id", ondelete="SET NULL"), nullable=True
    )
    language: Mapped[str] = mapped_column(String(8), nullable=False, default="en")
    is_closed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    messages: Mapped[list["ChatbotMessage"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="ChatbotMessage.id"
    )


class ChatbotMessage(Base, TimestampMixin):
    """Chat logging is minimised: category/citations are kept, content truncated."""

    __tablename__ = "chatbot_messages"
    __table_args__ = (
        Index("ix_chat_message_session", "session_id", "id"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("chatbot_sessions.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[ChatRole] = mapped_column(
        Enum(ChatRole, native_enum=False, length=16), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str | None] = mapped_column(String(8), nullable=True)
    response_category: Mapped[ChatResponseCategory | None] = mapped_column(
        Enum(ChatResponseCategory, native_enum=False, length=40), nullable=True
    )
    cited_record_ids: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    escalation_review_id: Mapped[int | None] = mapped_column(
        ForeignKey("reviews.id", ondelete="SET NULL"), nullable=True
    )
    injection_flagged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    session: Mapped["ChatbotSession"] = relationship(back_populates="messages")


class IdempotencyKey(Base, TimestampMixin):
    """Makes repeated POSTs (notably pipeline runs) safe to retry."""

    __tablename__ = "idempotency_keys"
    __table_args__ = (
        UniqueConstraint("scope", "key_value", name="uq_idempotency_scope_key"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scope: Mapped[str] = mapped_column(String(60), nullable=False)
    key_value: Mapped[str] = mapped_column(String(120), nullable=False)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    request_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    response_object_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    response_object_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
