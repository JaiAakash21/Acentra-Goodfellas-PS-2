from typing import Annotated, Any, Dict, Optional
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Path, Request, HTTPException, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.dependencies import get_store_dep, voice_principal
from app.models.enums import CallStatus, VoiceOutcome
from app.schemas.voice import VoiceCallback
from app.services import voice_service
from app.utils.common import ok
from backend.app.schemas.voice_callback import VoiceCallbackOutcome
from backend.app.integrations.firebase import get_db
from backend.app.security.audit_context import record_audit_event

router = APIRouter(tags=["voice"])


@router.post("/tasks/{task_id}/voice-callback")
async def voice_callback(
    task_id: Annotated[str, Path(pattern=r"^[A-Za-z0-9_{}-]{3,64}$")],
    request: Request,
    actor=Depends(voice_principal),
    store=Depends(get_store_dep),
):
    try:
        raw = await request.json()
    except Exception:
        raw = {}

    is_vapi = False
    tool_call_id = "call-outcome-tool-1"

    # Detect Vapi tool-call payload
    if isinstance(raw, dict) and "message" in raw:
        msg = raw["message"]
        if msg.get("type") in ("tool-calls", "function-call"):
            is_vapi = True
            tool_calls = msg.get("toolCalls", [])
            if tool_calls:
                tool_call = tool_calls[0]
                tool_call_id = tool_call.get("id", tool_call_id)
                args = tool_call.get("function", {}).get("arguments", {})
            else:
                args = msg.get("functionCall", {}).get("parameters", {})

            # If task_id in path is templated, resolve from Vapi call object
            if task_id in ("{task_id}", "%7Btask_id%7D"):
                resolved_id = (
                    msg.get("call", {})
                    .get("assistantOverrides", {})
                    .get("variableValues", {})
                    .get("task_id")
                )
                if resolved_id:
                    task_id = resolved_id

            vapi_status = args.get("status", "CONFIRMED")
            notes = args.get("notes", "")

            # Map Vapi status to enums
            if vapi_status == "CONFIRMED":
                outcome_m1 = VoiceOutcome.CONFIRMED
                outcome_cb = VoiceCallbackOutcome.CONFIRMED
            elif vapi_status in ("RESCHEDULE_REQUESTED", "RESCHEDULE_REQUEST"):
                outcome_m1 = VoiceOutcome.REQUESTED_CALLBACK
                outcome_cb = VoiceCallbackOutcome.RESCHEDULE_REQUEST
            elif vapi_status in ("UNREACHABLE", "NO_ANSWER"):
                outcome_m1 = VoiceOutcome.NO_ANSWER
                outcome_cb = VoiceCallbackOutcome.NO_ANSWER
            elif vapi_status == "DECLINED":
                outcome_m1 = VoiceOutcome.DECLINED
                outcome_cb = VoiceCallbackOutcome.DECLINED
            else:
                outcome_m1 = VoiceOutcome.CONFIRMED
                outcome_cb = VoiceCallbackOutcome.CONFIRMED

            body = VoiceCallback(
                call_id=f"vapi-{uuid.uuid4().hex[:8]}",
                status=CallStatus.COMPLETED,
                outcome=outcome_m1,
                patient_response=notes[:490] if notes else "Voice call outcome reported.",
                language="ta",
            )
        else:
            # End of call or status update from Vapi
            is_vapi = True
            body = VoiceCallback(
                call_id=f"vapi-{uuid.uuid4().hex[:8]}",
                status=CallStatus.COMPLETED,
                outcome=VoiceOutcome.CONFIRMED,
                patient_response="Call completed",
                language="ta",
            )
    else:
        # Standard Member 1 callback validation
        try:
            body = VoiceCallback.model_validate(raw)
        except ValidationError as e:
            raise RequestValidationError(e.errors())

        outcome_cb = (
            VoiceCallbackOutcome.CONFIRMED
            if body.outcome == VoiceOutcome.CONFIRMED
            else VoiceCallbackOutcome.DECLINED
            if body.outcome == VoiceOutcome.DECLINED
            else VoiceCallbackOutcome.NO_ANSWER
        )

    # Ensure task exists in store for Vapi or demo placeholder task IDs
    if store.get(f"tasks/{task_id}") is None and (is_vapi or task_id in ("task-1", "{task_id}", "%7Btask_id%7D")):
        for st in store.list("tasks"):
            if "cardiology" in str(st.get("title", "")).lower() or st.get("type") == "APPOINTMENT":
                task_id = st.get("task_id", task_id)
                break

    # 1. Process in Member 1 store
    task, dup = voice_service.process_callback(store, task_id, body, actor)

    # 2. Synchronize to Firestore and record execution + audit events
    case_id = task.get("case_id", "CASE-DEMO-001")
    now_iso = datetime.now(timezone.utc).isoformat()
    try:
        db = get_db()
        # Execution event
        exec_event_id = str(uuid.uuid4())
        db.collection("cases").document(case_id).collection("execution").document(exec_event_id).set({
            "id": exec_event_id,
            "event_type": "voice_callback",
            "task_id": task_id,
            "outcome": outcome_cb.value,
            "patient_notes": body.patient_response,
            "call_id": body.call_id,
            "timestamp": now_iso,
        })

        # Update task in Firestore
        new_firestore_status = "completed" if outcome_cb == VoiceCallbackOutcome.CONFIRMED else "pending_review" if outcome_cb == VoiceCallbackOutcome.RESCHEDULE_REQUEST else task.get("status", "in_progress")
        task_ref = db.collection("cases").document(case_id).collection("tasks").document(task_id)
        task_ref.update({
            "status": new_firestore_status,
            "last_voice_outcome": outcome_cb.value,
            "last_voice_call_id": body.call_id,
            "updated_at": now_iso,
        })

        # Audit record
        record_audit_event(
            actor=actor.actor_id if hasattr(actor, "actor_id") else "voice-telephony-system",
            role=actor.role if hasattr(actor, "role") else "SYSTEM",
            event="voice_callback:received",
            entity="task",
            entity_id=task_id,
            case_id=case_id,
            previous_state={"status": task.get("status")},
            new_state={"status": new_firestore_status, "outcome": outcome_cb.value},
            metadata={
                "call_id": body.call_id,
                "patient_response": body.patient_response,
            }
        )
    except Exception:
        pass

    resp_data = {"task_id": task_id, "status": task["status"], "voice": task["voice"], "duplicate": dup}
    if is_vapi:
        return {
            "results": [
                {
                    "toolCallId": tool_call_id,
                    "result": f"Outcome '{outcome_cb.value}' recorded successfully."
                }
            ],
            "data": resp_data,
            "message": "Voice callback recorded."
        }

    return ok(resp_data, "Duplicate callback ignored." if dup else "Voice callback recorded.")
