"""Human review queue and decisions. HOSPITAL_AUTHORITY / ADMIN only."""

from __future__ import annotations

from datetime import date, time
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, assert_hospital_scope, require_staff
from app.db.session import get_db
from app.models.enums import ReviewStatus
from app.schemas.common import InstructionResponse, Page, ReviewResponse
from app.services import review_service

router = APIRouter(prefix="/reviews", tags=["reviews"])


class ApproveRequest(BaseModel):
    notes: str | None = Field(default=None, max_length=2000)
    assigned_date: date | None = None
    assigned_time: time | None = None
    assigned_date_reason: str | None = Field(default=None, max_length=400)


class EditApproveRequest(ApproveRequest):
    edits: dict[str, Any] = Field(
        description="Corrected fields. Only fields editable for this instruction "
        "type are accepted; anything else is rejected."
    )


class RejectRequest(BaseModel):
    notes: str = Field(min_length=1, max_length=2000)


class ClarificationRequest(BaseModel):
    clarification_request: str = Field(min_length=1, max_length=2000)
    notes: str | None = Field(default=None, max_length=2000)


def _scoped(current: CurrentUser) -> list[int] | None:
    return None if current.is_admin else current.hospital_ids


def _to_response(review) -> ReviewResponse:
    payload = ReviewResponse.model_validate(review)
    if review.instruction is not None:
        payload.instruction = InstructionResponse.model_validate(review.instruction)
    return payload


@router.get("", response_model=Page[ReviewResponse], summary="Review queue")
def list_reviews(
    status_filter: ReviewStatus | None = Query(default=None, alias="status"),
    case_id: int | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> Page[ReviewResponse]:
    rows, total = review_service.list_reviews(
        db,
        hospital_ids=_scoped(current),
        case_id=case_id,
        status=status_filter,
        limit=limit,
        offset=offset,
    )
    return Page[ReviewResponse](
        items=[_to_response(r) for r in rows], total=total, limit=limit, offset=offset
    )


@router.get("/{review_id}", response_model=ReviewResponse, summary="Get one review item")
def get_review(
    review_id: int,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    review = review_service.get_review(db, review_id)
    assert_hospital_scope(current, review.hospital_id)
    return _to_response(review)


@router.post("/{review_id}/approve", response_model=ReviewResponse, summary="Approve as-is")
def approve(
    review_id: int,
    payload: ApproveRequest | None = None,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    review = review_service.get_review(db, review_id)
    assert_hospital_scope(current, review.hospital_id)
    body = payload or ApproveRequest()
    updated = review_service.decide(
        db,
        review_id=review_id,
        decision=ReviewStatus.APPROVED,
        reviewer_user_id=current.id,
        reviewer_role=current.role.value,
        notes=body.notes,
        assigned_date=body.assigned_date,
        assigned_time=body.assigned_time,
        assigned_date_reason=body.assigned_date_reason,
    )
    return _to_response(updated)


@router.post(
    "/{review_id}/edit-approve",
    response_model=ReviewResponse,
    summary="Correct fields and approve",
)
def edit_approve(
    review_id: int,
    payload: EditApproveRequest,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    review = review_service.get_review(db, review_id)
    assert_hospital_scope(current, review.hospital_id)
    updated = review_service.decide(
        db,
        review_id=review_id,
        decision=ReviewStatus.EDIT_APPROVED,
        reviewer_user_id=current.id,
        reviewer_role=current.role.value,
        notes=payload.notes,
        edits=payload.edits,
        assigned_date=payload.assigned_date,
        assigned_time=payload.assigned_time,
        assigned_date_reason=payload.assigned_date_reason,
    )
    return _to_response(updated)


@router.post("/{review_id}/reject", response_model=ReviewResponse, summary="Reject the item")
def reject(
    review_id: int,
    payload: RejectRequest,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    review = review_service.get_review(db, review_id)
    assert_hospital_scope(current, review.hospital_id)
    updated = review_service.decide(
        db,
        review_id=review_id,
        decision=ReviewStatus.REJECTED,
        reviewer_user_id=current.id,
        reviewer_role=current.role.value,
        notes=payload.notes,
    )
    return _to_response(updated)


@router.post(
    "/{review_id}/request-clarification",
    response_model=ReviewResponse,
    summary="Ask for clarification; item stays hidden from the patient",
)
def request_clarification(
    review_id: int,
    payload: ClarificationRequest,
    current: CurrentUser = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ReviewResponse:
    review = review_service.get_review(db, review_id)
    assert_hospital_scope(current, review.hospital_id)
    updated = review_service.decide(
        db,
        review_id=review_id,
        decision=ReviewStatus.CLARIFICATION_REQUESTED,
        reviewer_user_id=current.id,
        reviewer_role=current.role.value,
        notes=payload.notes,
        clarification_request=payload.clarification_request,
    )
    return _to_response(updated)
