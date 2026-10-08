from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from backend.app.services.task_service import TaskService
from backend.app.services.case_service import CaseService
from backend.app.security.auth import get_current_user, CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.security.audit_context import record_audit_event

router = APIRouter(tags=["Tasks"])


@router.post("/cases/{case_id}/tasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED, summary="Create a coordination task for a case")
def create_task_for_case(
    case_id: str,
    task_in: TaskCreate,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR])),
):
    case = CaseService.get_case_by_id(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    task = TaskService.create_task(case_id, task_in)
    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="tasks:create",
        entity="task",
        entity_id=task["id"],
        case_id=case_id,
        new_state={"status": task["status"], "requires_human_review": task["requires_human_review"]},
        metadata={"title": task["title"], "category": task["category"]},
    )
    return task


@router.get("/cases/{case_id}/tasks", response_model=List[TaskRead], summary="List all tasks for a specific discharge case")
def list_tasks_for_case(
    case_id: str,
    current_user: CurrentUser = Depends(get_current_user),
):
    case = CaseService.get_case_by_id(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Patient isolation
    if current_user.role == Role.PATIENT:
        if current_user.patient_id and current_user.patient_id != case["patient_id"]:
            raise HTTPException(status_code=403, detail="Access denied: cannot view tasks for another patient")
        if not current_user.patient_id and current_user.user_id != case["patient_id"]:
            raise HTTPException(status_code=403, detail="Access denied: cannot view tasks for another patient")

    tasks = TaskService.list_tasks_by_case(case_id)
    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="tasks:list_by_case",
        entity="tasks",
        entity_id=case_id,
        case_id=case_id,
    )
    return tasks


@router.patch("/tasks/{task_id}", response_model=TaskRead, summary="Update task details or status")
def update_task(
    task_id: str,
    task_update: TaskUpdate,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR, Role.REVIEWER])),
):
    current_task = TaskService.get_task_by_id(task_id)
    if not current_task:
        raise HTTPException(status_code=404, detail="Task not found")

    try:
        updated = TaskService.update_task(task_id, task_update)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))

    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="tasks:update",
        entity="task",
        entity_id=task_id,
        case_id=current_task.get("case_id"),
        previous_state={"status": current_task.get("status")},
        new_state={"status": updated.get("status")},
        metadata={"updated_fields": list(task_update.model_dump(exclude_unset=True).keys())},
    )
    return updated


@router.get("/tasks/{task_id}", response_model=TaskRead, summary="Get single task details")
def get_task(
    task_id: str,
    current_user: CurrentUser = Depends(get_current_user),
):
    task = TaskService.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Patient isolation
    if current_user.role == Role.PATIENT:
        case = CaseService.get_case_by_id(task["case_id"])
        if case and current_user.patient_id and current_user.patient_id != case["patient_id"]:
            raise HTTPException(status_code=403, detail="Access denied")

    return task
