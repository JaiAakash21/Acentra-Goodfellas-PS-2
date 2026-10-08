from datetime import date, datetime, timedelta, timezone
from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.schemas.case import CaseUpdate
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
    current_user: CurrentUser = Depends(get_current_user),
):
    if current_user.role not in (Role.ADMIN, Role.COORDINATOR, Role.REVIEWER, Role.PATIENT):
        raise HTTPException(status_code=403, detail="Access denied")
    current_task = TaskService.get_task_by_id(task_id)
    if not current_task:
        raise HTTPException(status_code=404, detail="Task not found")
    if current_user.role == Role.PATIENT:
        case = CaseService.get_case_by_id(current_task["case_id"])
        patient_id = current_user.patient_id or current_user.user_id
        if not case or case.get("patient_id") != patient_id:
            raise HTTPException(status_code=403, detail="Access denied")
        requested = task_update.model_dump(exclude_unset=True)
        status_value = requested.get("status")
        status_value = status_value.value if hasattr(status_value, "value") else status_value
        allowed_statuses = {"completed"}
        if current_task.get("status", "").lower() == "completed":
            allowed_statuses.add("pending")
        if set(requested) != {"status"} or status_value not in allowed_statuses:
            raise HTTPException(status_code=403, detail="Patients may only mark their own tasks complete")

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


@router.get("/tasks", summary="List tasks available to the current user")
def list_all_tasks(
    case_id: Optional[str] = None,
    current_user: CurrentUser = Depends(get_current_user),
):
    patient_id = None
    if current_user.role == Role.PATIENT:
        patient_id = current_user.patient_id or current_user.user_id
    return TaskService.list_all_tasks(patient_id=patient_id, case_id=case_id)


class TaskGenPayload(BaseModel):
    text: Optional[str] = None
    case_id: Optional[str] = None


@router.post("/tasks/generate-from-summary", summary="Extract tasks from a discharge summary with the local LLM")
def generate_tasks_from_summary(
    payload: Optional[TaskGenPayload] = None,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR, Role.REVIEWER, Role.PATIENT])),
):
    from carebridge.intelligence.models import ExtractedPage
    from carebridge.intelligence.ai_extractor import extract_instructions_with_ai
    import uuid
    from datetime import datetime, timezone

    case_id = payload.case_id if payload else None
    case = CaseService.get_case_by_id(case_id) if case_id else None
    if case_id and not case:
        raise HTTPException(status_code=404, detail="Discharge case not found")

    if not case:
        patient_id = (current_user.patient_id or current_user.user_id) if current_user.role == Role.PATIENT else None
        cases = CaseService.list_cases(patient_id=patient_id)
        case = cases[0] if cases else None
        case_id = case.get("id") if case else None

    if not case or not case_id:
        raise HTTPException(status_code=404, detail="No discharge case is available for task generation")
    if current_user.role == Role.PATIENT and case.get("patient_id") != (current_user.patient_id or current_user.user_id):
        raise HTTPException(status_code=403, detail="Access denied")

    summary_text = (
        (payload.text if payload and payload.text else None)
        or case.get("summary_text")
        or case.get("summary")
    )
    if not summary_text or not summary_text.strip():
        raise HTTPException(status_code=422, detail="The discharge case has no summary to process")

    CaseService.update_case(case_id, CaseUpdate(summary=summary_text))
    case["summary"] = summary_text
    case["summary_text"] = summary_text

    pages = [ExtractedPage(page_number=1, text=summary_text)]
    instructions, extraction_errors = extract_instructions_with_ai(pages, case_id)

    now_iso = datetime.now(timezone.utc).isoformat()
    generated_tasks = []

    for idx, inst in enumerate(instructions):
        t_id = f"task-gen-{idx + 1}-{uuid.uuid4().hex[:4]}"
        t_type = inst.type.value.upper()
        if t_type in ("REFERRAL", "INSTRUCTION", "UNKNOWN"):
            t_type = "FOLLOW_UP" if t_type == "REFERRAL" else "OTHER"

        due_date = inst.date
        if not due_date and inst.relative_days is not None:
            discharge_date = str(case.get("discharge_date") or "")[:10]
            try:
                base_date = date.fromisoformat(discharge_date)
            except ValueError:
                base_date = date.today()
            due_date = (base_date + timedelta(days=inst.relative_days)).isoformat()

        raw_title = inst.title or f"{t_type.capitalize()} Follow-up"
        if len(raw_title) > 90:
            raw_title = raw_title[:90] + "..."

        task_item = {
            "id": t_id,
            "case_id": case_id,
            "patient_id": case["patient_id"],
            "title": raw_title,
            "description": inst.original_text,
            "type": t_type,
            "category": t_type,
            "status": "PENDING",
            "due_date": due_date,
            "date": due_date,
            "time": None,
            "timeOfDay": None,
            "priority": "HIGH" if t_type in ("MEDICATION", "WARNING") else "MEDIUM",
            "created_at": now_iso,
            "updated_at": now_iso,
            "evidence": {
                "document_id": "Summary/Patient",
                "page": 1,
                "source_text": inst.original_text,
                "section": t_type,
            }
        }
        generated_tasks.append(task_item)

    generated_tasks = TaskService.replace_case_tasks(case_id, generated_tasks)

    return {
        "success": True,
        "count": len(generated_tasks),
        "tasks": generated_tasks,
        "errors": extraction_errors,
    }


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

