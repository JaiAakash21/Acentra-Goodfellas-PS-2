from typing import List, Optional
from pydantic import BaseModel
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


@router.get("/tasks", summary="List all tasks across Firestore database")
def list_all_tasks(
    current_user: CurrentUser = Depends(get_current_user),
):
    try:
        from backend.app.integrations.firestore import firestore_client
        docs = firestore_client.db.collection("tasks").stream()
        tasks = [d.to_dict() for d in docs]
        tasks.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
        return tasks
    except Exception as e:
        return []


class TaskGenPayload(BaseModel):
    text: Optional[str] = None


@router.post("/tasks/generate-from-summary", summary="Extract and split tasks from Summary/Patient text using Gemini 1.5 AI")
def generate_tasks_from_summary(
    payload: Optional[TaskGenPayload] = None,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR, Role.REVIEWER, Role.PATIENT])),
):
    from backend.app.integrations.firestore import firestore_client
    from carebridge.intelligence.models import ExtractedPage
    from carebridge.intelligence.ai_extractor import extract_instructions_with_ai
    import uuid
    from datetime import datetime, timezone

    summary_text = (payload.text if payload and payload.text else None) or firestore_client.get_summary_text()
    if payload and payload.text:
        firestore_client.save_patient_summary(payload.text)

    if not summary_text or len(summary_text.strip()) == 0:
<<<<<<< HEAD
        summary_text = (
            "Patient is discharged on Tab Aspirin 75mg daily in morning after food. "
            "Follow-up appointment with Dr. Sharma in Cardiology OPD on 2026-10-18 at 10:00 AM. "
            "Perform CBC and Serum Creatinine lab test on 2026-10-15. "
            "Clean surgical wound with normal saline and apply sterile dressing daily. "
            "Maintain low-sodium diet (<2g/day) and light 15-min walks daily. "
            "WARNING: Seek immediate ER if chest pain, shortness of breath, or fever > 101F occurs."
        )
=======
        return {
            "success": False,
            "count": 0,
            "tasks": [],
            "message": "No discharge summary text found in Firestore. Please ingest a summary on the Hospital Dashboard first."
        }
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

    pages = [ExtractedPage(page_number=1, text=summary_text)]
    case_id = "case-patient-001"
    instructions = extract_instructions_with_ai(pages, case_id)

    now_iso = datetime.now(timezone.utc).isoformat()
    generated_tasks = []

    for idx, inst in enumerate(instructions):
        t_id = f"task-gen-{idx + 1}-{uuid.uuid4().hex[:4]}"
<<<<<<< HEAD
        t_type = (inst.category or "OTHER").upper()
        if t_type not in ("MEDICATION", "APPOINTMENT", "TEST", "WOUND_CARE", "REHABILITATION", "DIET", "WARNING"):
=======
        inst_type_str = inst.type.value if hasattr(inst.type, 'value') else str(inst.type)
        t_type = inst_type_str.upper()
        if t_type not in ("MEDICATION", "APPOINTMENT", "TEST", "WOUND_CARE", "REHABILITATION", "DIET", "WARNING", "INSTRUCTION"):
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
            t_type = "OTHER"

        due_date = "2026-10-15"
        if t_type == "APPOINTMENT":
<<<<<<< HEAD
            due_date = "2026-10-18"
=======
            due_date = "2026-10-20"
        elif inst.date:
            due_date = inst.date

        raw_title = inst.title or inst.original_text or f"{t_type.capitalize()} Follow-up"
        if len(raw_title) > 90:
            raw_title = raw_title[:90] + "..."

        raw_desc = inst.original_text or inst.patient_text or inst.title or "Instruction extracted from clinical summary."
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

        task_item = {
            "id": t_id,
            "case_id": case_id,
            "patient_id": "SYN-PAT-001",
<<<<<<< HEAD
            "title": inst.field or f"{t_type.capitalize()} Follow-up",
            "description": inst.verbatim_citation or f"Instruction extracted by Gemini AI: {inst.field}",
=======
            "title": raw_title,
            "description": raw_desc,
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
            "type": t_type,
            "category": t_type,
            "status": "PENDING",
            "due_date": due_date,
            "date": due_date,
            "time": "10:00 AM",
            "timeOfDay": "Morning",
            "priority": "HIGH" if t_type in ("MEDICATION", "WARNING") else "MEDIUM",
            "location": "Hospital Outpatient Clinic",
            "doctorName": "Dr. A. Sharma",
            "created_at": now_iso,
            "updated_at": now_iso,
            "evidence": {
                "document_id": "Summary/Patient",
                "page": 1,
<<<<<<< HEAD
                "source_text": inst.verbatim_citation,
=======
                "source_text": inst.original_text or raw_title,
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
                "section": t_type,
            }
        }
        generated_tasks.append(task_item)

    if generated_tasks:
        firestore_client.clear_and_project_task_list(generated_tasks)

    return {
        "success": True,
        "count": len(generated_tasks),
        "tasks": generated_tasks,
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

