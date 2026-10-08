import uuid
from typing import Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.schemas.voice_callback import VoiceCallbackPayload, VoiceCallbackResponse, VoiceCallbackOutcome
from backend.app.services.task_service import TaskService
from backend.app.schemas.task import TaskUpdate, TaskStatus
from backend.app.integrations.firebase import get_db
from backend.app.security.audit_context import record_audit_event
from backend.app.security.auth import get_current_user, CurrentUser

router = APIRouter(tags=["Voice Callback"])


@router.post("/tasks/{task_id}/voice-callback", response_model=VoiceCallbackResponse, summary="Process automated telephony callback results for a task")
def process_voice_callback(
    task_id: str,
    payload: VoiceCallbackPayload,
    current_user: Optional[CurrentUser] = Depends(get_current_user),
):
    """
    Webhook / API endpoint for voice callback execution.
    Updates task state through canonical workflow, appends audit log,
    and updates Firestore for realtime listeners.
    """
    task = TaskService.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    case_id = task["case_id"]
    previous_status = task.get("status")
    outcome = payload.outcome

    # Canonical state workflow transitions based on outcome
    new_status = previous_status
    needs_review = False

    if outcome == VoiceCallbackOutcome.CONFIRMED:
        new_status = TaskStatus.COMPLETED.value
        needs_review = False
    elif outcome == VoiceCallbackOutcome.NO_ANSWER:
        new_status = TaskStatus.IN_PROGRESS.value
        needs_review = False
    elif outcome in (
        VoiceCallbackOutcome.ADMIN_BLOCKER,
        VoiceCallbackOutcome.CLINICAL_QUESTION,
        VoiceCallbackOutcome.RESCHEDULE_REQUEST,
    ):
        new_status = TaskStatus.PENDING_REVIEW.value
        needs_review = True
    elif outcome == VoiceCallbackOutcome.DECLINED:
        new_status = TaskStatus.CANCELLED.value
        needs_review = True

    now_iso = datetime.now(timezone.utc).isoformat()
    db = get_db()

    # 1. Update task in Firestore
    task_ref = db.collection("cases").document(case_id).collection("tasks").document(task_id)
    task_ref.update({
        "status": new_status,
        "requires_human_review": needs_review or task.get("requires_human_review", False),
        "last_voice_outcome": outcome.value,
        "last_voice_call_id": payload.call_id,
        "updated_at": now_iso,
    })

    # 2. Append execution event in cases/{caseId}/execution/{eventId}
    exec_event_id = str(uuid.uuid4())
    db.collection("cases").document(case_id).collection("execution").document(exec_event_id).set({
        "id": exec_event_id,
        "event_type": "voice_callback",
        "task_id": task_id,
        "outcome": outcome.value,
        "duration_seconds": payload.duration_seconds,
        "transcript_summary": payload.transcript_summary,
        "patient_notes": payload.patient_notes,
        "needs_review": needs_review,
        "timestamp": now_iso,
    })

    # 3. Append-only audit record in cases/{caseId}/audit/{eventId}
    actor_id = current_user.user_id if current_user else "voice-telephony-system"
    actor_role = current_user.role.value if current_user else "SYSTEM"
    record_audit_event(
        actor=actor_id,
        role=actor_role,
        event="voice_callback:received",
        entity="task",
        entity_id=task_id,
        case_id=case_id,
        previous_state={"status": previous_status},
        new_state={"status": new_status, "outcome": outcome.value, "needs_review": needs_review},
        metadata={
            "call_id": payload.call_id,
            "patient_phone": payload.patient_phone,
            "transcript_summary": payload.transcript_summary,
        }
    )

    return VoiceCallbackResponse(
        acknowledged=True,
        task_id=task_id,
        case_id=case_id,
        new_task_status=new_status,
        needs_review=needs_review,
        message=f"Voice callback outcome '{outcome.value}' processed successfully into Firestore.",
    )
