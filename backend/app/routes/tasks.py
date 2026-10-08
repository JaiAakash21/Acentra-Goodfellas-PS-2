from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.dependencies import get_current_user, get_store_dep
from app.schemas.task import TaskPatch
from app.services import authorization_service as authz
from app.services import task_service
from app.utils.common import ok

router = APIRouter(prefix="/tasks", tags=["tasks"])
TaskId = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{3,40}$")]


@router.get("")
def list_tasks(case_id: Annotated[str | None, Query(pattern=r"^[A-Za-z0-9_-]{3,40}$")] = None,
               user=Depends(get_current_user), store=Depends(get_store_dep)):
    if case_id is None:
        from app.services.case_service import list_cases
        out = []
        for c in list_cases(store, user):
            out.extend(task_service.list_tasks(store, user, c["case_id"]))
        return ok({"case_id": None, "tasks": out})
    return ok({"case_id": case_id, "tasks": task_service.list_tasks(store, user, case_id)})


@router.get("/{task_id}")
def get_task(task_id: TaskId, user=Depends(get_current_user), store=Depends(get_store_dep)):
    return ok(authz.task_view(user, task_service.get_task_for(store, user, task_id)))


@router.patch("/{task_id}")
def patch_task(task_id: TaskId, body: TaskPatch, user=Depends(get_current_user), store=Depends(get_store_dep)):
    return ok(task_service.patch_task(store, user, task_id, body), "Task updated successfully.")
