from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.db.session import get_db
from backend.app.schemas.review import ReviewCreate, ReviewRead, ReviewDecision
from backend.app.services.review_service import ReviewService
from backend.app.security.auth import CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.security.audit_context import record_audit_event
from backend.app.integrations.firestore import firestore_client

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.get("/pending", response_model=List[ReviewRead], summary="List pending human-in-the-loop reviews")
def list_pending_reviews(
    case_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.CLINICIAN, Role.COORDINATOR])),
):
    reviews = ReviewService.list_pending_reviews(db, case_id=case_id)
    record_audit_event(
        db=db,
        user=current_user,
        action="reviews:list_pending",
        resource_type="reviews",
        details=f"Retrieved {len(reviews)} pending clinical reviews",
    )
    return reviews


@router.post("", response_model=ReviewRead, status_code=status.HTTP_201_CREATED, summary="Submit clinical action for human review")
def submit_for_review(
    review_in: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.CLINICIAN, Role.COORDINATOR])),
):
    review = ReviewService.create_review_request(db, review_in)
    record_audit_event(
        db=db,
        user=current_user,
        action="reviews:submit",
        resource_type="review",
        resource_id=review.id,
        details=f"Submitted task {review.task_id} for clinical review",
    )
    firestore_client.project_timeline_event(review.case_id, {"type": "review_submitted", "review_id": review.id})
    return review


@router.post("/{review_id}/decision", response_model=ReviewRead, summary="Record human-in-the-loop clinical decision")
def apply_review_decision(
    review_id: str,
    decision_in: ReviewDecision,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.CLINICIAN])),
):
    review = ReviewService.apply_decision(db, review_id, decision_in)
    if not review:
        raise HTTPException(status_code=404, detail="Review item not found")
    
    record_audit_event(
        db=db,
        user=current_user,
        action="reviews:decision",
        resource_type="review",
        resource_id=review_id,
        details=f"Clinician decision '{decision_in.decision.value}' recorded with rationale: {decision_in.clinical_rationale}",
    )
    firestore_client.project_timeline_event(
        review.case_id,
        {"type": "review_decision", "review_id": review_id, "status": review.status}
    )
    return review
