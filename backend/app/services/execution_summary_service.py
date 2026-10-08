from typing import Optional
from sqlalchemy.orm import Session
from backend.app.models.case import Case
from backend.app.models.task import Task
from backend.app.models.review import Review
from backend.app.schemas.execution_summary import ExecutionSummaryRead, TaskExecutionStatus


class ExecutionSummaryService:
    @staticmethod
    def get_summary_by_case(db: Session, case_id: str) -> Optional[ExecutionSummaryRead]:
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            return None

        tasks = db.query(Task).filter(Task.case_id == case_id).all()
        task_statuses = []
        pending_review_count = 0
        approved_count = 0
        completed_count = 0

        for t in tasks:
            review = db.query(Review).filter(Review.task_id == t.id).first()
            review_status = review.status if review else None

            if t.status == "pending_review":
                pending_review_count += 1
            if review and review.status == "approved":
                approved_count += 1
            if t.status == "completed":
                completed_count += 1

            task_statuses.append(
                TaskExecutionStatus(
                    task_id=t.id,
                    title=t.title,
                    category=t.category,
                    status=t.status,
                    requires_human_review=t.requires_human_review,
                    review_status=review_status,
                )
            )

        return ExecutionSummaryRead(
            case_id=case.id,
            patient_id=case.patient_id,
            status=case.status,
            total_tasks=len(tasks),
            pending_review_count=pending_review_count,
            approved_count=approved_count,
            completed_count=completed_count,
            tasks=task_statuses,
            last_orchestration_run=case.updated_at,
            metadata={"synthetic_mrn": case.synthetic_mrn},
        )
