from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.schemas.review import ReviewCreate, ReviewRead, ReviewResolution
from backend.app.services.review_service import ReviewService
from backend.app.security.auth import CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.security.audit_context import record_audit_event

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.get("", response_model=List[ReviewRead], summary="List clinical reviews")
def list_reviews(
    case_id: Optional[str] = None,
    status: Optional[str] = None,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.REVIEWER, Role.COORDINATOR])),
):
    reviews = ReviewService.list_reviews(case_id=case_id, status=status)
    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="reviews:list",
        entity="reviews",
        entity_id="all",
        metadata={"count": len(reviews), "status_filter": status, "case_id": case_id},
    )
    return reviews


@router.post("", response_model=ReviewRead, status_code=status.HTTP_201_CREATED, summary="Submit item for clinical review")
def submit_for_review(
    review_in: ReviewCreate,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR, Role.REVIEWER])),
):
    review = ReviewService.create_review(review_in.case_id, review_in)
    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="reviews:submit",
        entity="review",
        entity_id=review["id"],
        case_id=review_in.case_id,
        new_state={"status": review["status"], "task_id": review_in.task_id},
        metadata={"clinical_rationale": review_in.clinical_rationale},
    )
    return review


@router.post("/{review_id}/resolve", response_model=ReviewRead, summary="Resolve a clinical review (Approve, Reject, Modify)")
def resolve_review(
    review_id: str,
    resolution: ReviewResolution,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.REVIEWER])),
):
    """
    Clinician/Reviewer human-in-the-loop decision resolution.
    Strictly enforced: only REVIEWER and ADMIN roles are authorized.
    """
    resolved = ReviewService.resolve_review(
        review_id=review_id,
        resolution=resolution,
        reviewer_user=current_user,
    )
    if not resolved:
        raise HTTPException(status_code=404, detail="Review item not found")
    return resolved


@router.get("/pending", response_model=List[ReviewRead], summary="List pending clinical reviews")
def list_pending_reviews(
    case_id: Optional[str] = None,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.REVIEWER, Role.COORDINATOR])),
):
    return ReviewService.list_reviews(case_id=case_id, status="pending")
