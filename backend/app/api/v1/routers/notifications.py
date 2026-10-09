"""In-app notifications for the signed-in user."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, get_current_user
from app.db.session import get_db
from app.schemas.common import NotificationResponse
from app.services import notification_service

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationResponse], summary="My notifications")
def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NotificationResponse]:
    rows = notification_service.list_for_user(
        db, user_id=current.id, unread_only=unread_only, limit=limit
    )
    return [NotificationResponse.model_validate(n) for n in rows]


@router.post(
    "/{notification_id}/read",
    response_model=NotificationResponse,
    summary="Mark a notification as read",
)
def mark_read(
    notification_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationResponse:
    notification = notification_service.mark_read(
        db, notification_id=notification_id, user_id=current.id
    )
    return NotificationResponse.model_validate(notification)
