from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.db.session import get_db
from backend.app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from backend.app.services.task_service import TaskService
from backend.app.security.auth import get_current_user, CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.security.audit_context import record_audit_event
from backend.app.integrations.firestore import firestore_client

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("/case/{case_id}", response_model=List[TaskRead], summary="List tasks for a specific discharge case")
def list_tasks_for_case(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    tasks = TaskService.list_tasks_by_case(db, case_id)
    record_audit_event(
        db=db,
        user=current_user,
        action="tasks:list_by_case",
        resource_type="case_tasks",
        resource_id=case_id,
    )
    return tasks


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED, summary="Create a coordination task")
def create_task(
    task_in: TaskCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.CLINICIAN, Role.COORDINATOR])),
):
    task = TaskService.create_task(db, task_in)
    record_audit_event(
        db=db,
        user=current_user,
        action="tasks:create",
        resource_type="task",
        resource_id=task.id,
        details=f"Created task '{task.title}' (clinical={task.is_clinical}, review_required={task.requires_human_review})",
    )
    firestore_client.project_task_update(task.id, {"title": task.title, "status": task.status})
    return task


@router.get("/{task_id}", response_model=TaskRead, summary="Get task details by ID")
def get_task(
    task_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    task = TaskService.get_task_by_id(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    record_audit_event(
        db=db,
        user=current_user,
        action="tasks:read",
        resource_type="task",
        resource_id=task_id,
    )
    return task


@router.patch("/{task_id}", response_model=TaskRead, summary="Update task details or status")
def update_task(
    task_id: str,
    task_update: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.CLINICIAN, Role.COORDINATOR])),
):
    task = TaskService.update_task(db, task_id, task_update)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    record_audit_event(
        db=db,
        user=current_user,
        action="tasks:update",
        resource_type="task",
        resource_id=task_id,
        details=f"Updated task status/data: {list(task_update.model_dump(exclude_unset=True).keys())}",
    )
    firestore_client.project_task_update(task_id, {"status": task.status})
    return task
