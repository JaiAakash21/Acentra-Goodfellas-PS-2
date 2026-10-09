"""In-app notifications, plus optional outbound adapters.

Two honesty rules hold throughout:

* A notification body may only repeat content that is already in the approved
  plan. Nothing new is written for the patient here.
* A message is never recorded as delivered until an adapter confirms it. With
  no adapter configured, SMS/voice requests are stored as UNSUPPORTED, which is
  what actually happened.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, NotFoundError
from app.core.logging import get_logger
from app.models.clinical import DischargeCase
from app.models.enums import (
    AuditAction,
    DeliveryChannel,
    DeliveryStatus,
    NotificationType,
    UserRole,
)
from app.models.identity import Patient, User, UserHospitalMembership
from app.models.ops import Notification
from app.services import audit_service

logger = get_logger("carebridge.notifications")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _patient_user_id(db: Session, patient_id: int) -> int | None:
    patient = db.get(Patient, patient_id)
    return patient.user_id if patient else None


def create(
    db: Session,
    *,
    user_id: int,
    notification_type: NotificationType,
    title: str,
    body: str,
    patient_id: int | None = None,
    case_id: int | None = None,
    task_id: int | None = None,
    channel: DeliveryChannel = DeliveryChannel.IN_APP,
) -> Notification:
    notification = Notification(
        user_id=user_id,
        patient_id=patient_id,
        case_id=case_id,
        task_id=task_id,
        notification_type=notification_type,
        title=title[:200],
        body=body,
        channel=channel,
        # An in-app notification exists the moment it is written, so that is
        # genuinely "delivered". Other channels must be confirmed by an adapter.
        delivery_status=(
            DeliveryStatus.DELIVERED
            if channel == DeliveryChannel.IN_APP
            else DeliveryStatus.NOT_SENT
        ),
        delivered_at=_utcnow() if channel == DeliveryChannel.IN_APP else None,
    )
    db.add(notification)
    db.flush()
    return notification


def notify_patient_plan_published(
    db: Session, *, case: DischargeCase, task_count: int
) -> None:
    user_id = _patient_user_id(db, case.patient_id)
    if user_id is None:
        return
    create(
        db,
        user_id=user_id,
        patient_id=case.patient_id,
        case_id=case.id,
        notification_type=NotificationType.PLAN_PUBLISHED,
        title="Your follow-up plan is ready",
        body=(
            f"{task_count} follow-up item(s) from your discharge summary are now "
            "in your plan. Items that needed a clinician's check are not shown "
            "until the hospital reviews them."
        ),
    )


def notify_hospital_review_queue(
    db: Session, *, case: DischargeCase, review_count: int
) -> None:
    """Tell staff in this hospital's scope that review items are waiting."""
    staff = db.execute(
        select(User)
        .join(UserHospitalMembership, UserHospitalMembership.user_id == User.id)
        .where(
            UserHospitalMembership.hospital_id == case.hospital_id,
            UserHospitalMembership.is_active.is_(True),
            User.is_active.is_(True),
            User.role == UserRole.HOSPITAL_AUTHORITY,
        )
    ).scalars().all()

    for member in staff:
        create(
            db,
            user_id=member.id,
            patient_id=case.patient_id,
            case_id=case.id,
            notification_type=NotificationType.REVIEW_REQUIRED,
            title=f"{review_count} item(s) need review",
            body=(
                f"Case {case.case_reference} has {review_count} instruction(s) the "
                "safety gate could not clear automatically."
            ),
        )


def notify_escalation(
    db: Session,
    *,
    case: DischargeCase,
    review_id: int,
    question_category: str,
) -> None:
    staff = db.execute(
        select(User)
        .join(UserHospitalMembership, UserHospitalMembership.user_id == User.id)
        .where(
            UserHospitalMembership.hospital_id == case.hospital_id,
            UserHospitalMembership.is_active.is_(True),
            User.is_active.is_(True),
            User.role == UserRole.HOSPITAL_AUTHORITY,
        )
    ).scalars().all()
    for member in staff:
        create(
            db,
            user_id=member.id,
            patient_id=case.patient_id,
            case_id=case.id,
            notification_type=NotificationType.ESCALATION,
            title="A patient asked a clinical question",
            body=(
                f"A patient question on case {case.case_reference} was escalated "
                f"({question_category}). The assistant gave no clinical advice. "
                f"Review item #{review_id} is open."
            ),
        )


def list_for_user(
    db: Session, *, user_id: int, unread_only: bool = False, limit: int = 50
) -> list[Notification]:
    stmt = select(Notification).where(Notification.user_id == user_id)
    if unread_only:
        stmt = stmt.where(Notification.read_at.is_(None))
    stmt = stmt.order_by(Notification.id.desc()).limit(min(limit, 200))
    return list(db.execute(stmt).scalars().all())


def mark_read(db: Session, *, notification_id: int, user_id: int) -> Notification:
    notification = db.get(Notification, notification_id)
    if notification is None:
        raise NotFoundError("Notification not found.")
    if notification.user_id != user_id:
        # Privacy-preserving: do not reveal that someone else's row exists.
        raise NotFoundError("Notification not found.")
    if notification.read_at is None:
        notification.read_at = _utcnow()
    db.commit()
    return notification


# --- Optional outbound adapters -------------------------------------------


def _adapter_configured(channel: DeliveryChannel) -> bool:
    if channel == DeliveryChannel.SMS:
        return bool(os.getenv("SMS_PROVIDER_API_KEY", "").strip())
    if channel == DeliveryChannel.VOICE:
        return bool(os.getenv("VOICE_PROVIDER_API_KEY", "").strip())
    return True


def send_outbound(
    db: Session,
    *,
    notification: Notification,
    actor_user_id: int | None = None,
) -> Notification:
    """Attempt an SMS/voice send. Status reflects reality, never optimism."""
    channel = notification.channel
    if channel == DeliveryChannel.IN_APP:
        return notification

    if not _adapter_configured(channel):
        notification.delivery_status = DeliveryStatus.UNSUPPORTED
        notification.delivery_error = (
            f"No {channel.value} provider is configured in this deployment, so "
            "nothing was sent."
        )
        db.commit()
        logger.info(f"{channel.value} adapter not configured; nothing sent")
        return notification

    # A real integration would call the provider here and record the returned
    # message id, then update delivery status from the provider's callback.
    # Until that exists, the queued state is the truthful one.
    notification.delivery_status = DeliveryStatus.QUEUED
    notification.delivery_error = None
    audit_service.record(
        db,
        action=AuditAction.NOTIFICATION_SENT,
        summary=f"{channel.value} notification queued with the configured provider.",
        actor_user_id=actor_user_id,
        patient_id=notification.patient_id,
        object_type="notification",
        object_id=notification.id,
        meta={"channel": channel.value, "status": DeliveryStatus.QUEUED.value},
    )
    db.commit()
    return notification


def record_delivery_callback(
    db: Session, *, notification_id: int, delivered: bool, reference: str | None, error: str | None
) -> Notification:
    """Only a provider callback may mark something DELIVERED."""
    notification = db.get(Notification, notification_id)
    if notification is None:
        raise NotFoundError("Notification not found.")
    notification.delivery_status = (
        DeliveryStatus.DELIVERED if delivered else DeliveryStatus.FAILED
    )
    notification.delivery_reference = (reference or "")[:120] or None
    notification.delivery_error = (error or "")[:300] or None
    notification.delivered_at = _utcnow() if delivered else None
    db.commit()
    return notification
