from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.task import Task
from backend.app.schemas.task import TaskCreate, TaskUpdate


class TaskService:
    @staticmethod
    def get_task_by_id(db: Session, task_id: str) -> Optional[Task]:
        return db.query(Task).filter(Task.id == task_id).first()

    @staticmethod
    def list_tasks_by_case(db: Session, case_id: str) -> List[Task]:
        return db.query(Task).filter(Task.case_id == case_id).all()

    @staticmethod
    def create_task(db: Session, task_in: TaskCreate) -> Task:
        # Enforce that clinical tasks start in pending_review
        initial_status = "pending_review" if task_in.requires_human_review else "pending"
        db_task = Task(
            case_id=task_in.case_id,
            title=task_in.title,
            description=task_in.description,
            category=task_in.category,
            status=initial_status,
            requires_human_review=task_in.requires_human_review,
            is_clinical=task_in.is_clinical,
            assigned_role=task_in.assigned_role,
            due_date=task_in.due_date,
        )
        db.add(db_task)
        db.commit()
        db.refresh(db_task)
        return db_task

    @staticmethod
    def update_task(db: Session, task_id: str, task_update: TaskUpdate) -> Optional[Task]:
        db_task = db.query(Task).filter(Task.id == task_id).first()
        if not db_task:
            return None
        update_data = task_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:
                setattr(db_task, key, value.value if hasattr(value, "value") else value)
        db.commit()
        db.refresh(db_task)
        return db_task
