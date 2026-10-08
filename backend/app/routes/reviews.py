from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.dependencies import get_current_user, get_store_dep
from app.models.enums import ReviewStatus
from app.schemas.review import ReviewResolve
from app.services import review_service
from app.utils.common import ok

router = APIRouter(prefix="/reviews", tags=["reviews"])
ReviewId = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{3,40}$")]


@router.get("")
def list_reviews(status: Annotated[ReviewStatus | None, Query()] = None, user=Depends(get_current_user),
                 store=Depends(get_store_dep)):
    return ok(review_service.list_reviews(store, user, status.value if status else None))


@router.get("/{review_id}")
def get_review(review_id: ReviewId, user=Depends(get_current_user), store=Depends(get_store_dep)):
    return ok(review_service.get_review(store, user, review_id))


@router.post("/{review_id}/resolve")
def resolve(review_id: ReviewId, body: ReviewResolve, user=Depends(get_current_user), store=Depends(get_store_dep)):
    return ok(review_service.resolve_review(store, user, review_id, body), f"Review {body.action.value} recorded.")
