from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.review import Review
from backend.app.models.task import Task
from backend.app.schemas.review import ReviewCreate, ReviewDecision, ReviewStatus


class ReviewService:
    @staticmethod
    def get_review_by_id(db: Session, review_id: str) -> Optional[Review]:
        return db.query(Review).filter(Review.id == review_id).first()

    @staticmethod
    def list_pending_reviews(db: Session, case_id: Optional[str] = None) -> List[Review]:
        query = db.query(Review).filter(Review.status == "pending")
        if case_id:
            query = query.filter(Review.case_id == case_id)
        return query.all()

    @staticmethod
    def create_review_request(db: Session, review_in: ReviewCreate) -> Review:
        db_review = Review(
            case_id=review_in.case_id,
            task_id=review_in.task_id,
            reviewer_id=review_in.reviewer_id,
            reviewer_role=review_in.reviewer_role,
            status="pending",
            clinical_rationale=review_in.clinical_rationale,
            reviewer_notes=review_in.reviewer_notes,
        )
        db.add(db_review)
        db.commit()
        db.refresh(db_review)
        return db_review

    @staticmethod
    def apply_decision(db: Session, review_id: str, decision_in: ReviewDecision) -> Optional[Review]:
        db_review = db.query(Review).filter(Review.id == review_id).first()
        if not db_review:
            return None
        
        db_review.status = decision_in.decision.value
        if decision_in.reviewer_notes:
            db_review.reviewer_notes = decision_in.reviewer_notes
        if decision_in.clinical_rationale:
            db_review.clinical_rationale = decision_in.clinical_rationale
        
        # If associated with a task, update task status accordingly
        if db_review.task_id:
            task = db.query(Task).filter(Task.id == db_review.task_id).first()
            if task:
                if decision_in.decision == ReviewStatus.APPROVED:
                    task.status = "in_progress"
                elif decision_in.decision == ReviewStatus.REJECTED:
                    task.status = "cancelled"
                elif decision_in.decision == ReviewStatus.MODIFIED:
                    task.status = "pending_review"

        db.commit()
        db.refresh(db_review)
        return db_review
