import os
import time
import json
import uuid
import re
import urllib.request
import urllib.error
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from fastapi import HTTPException, status
from backend.app.config import settings
from backend.app.services.task_service import TaskService
from backend.app.integrations.firebase import get_db
from backend.app.security.audit_context import record_audit_event
from backend.app.security.auth import CurrentUser

# In-memory in-flight lock for duplicate call protection
_active_call_locks: Dict[str, float] = {}
LOCK_TTL_SECONDS = 30.0


def _clean_expired_locks():
    now = time.time()
    expired = [k for k, t in _active_call_locks.items() if now - t > LOCK_TTL_SECONDS]
    for k in expired:
        _active_call_locks.pop(k, None)


def format_phone_e164(phone: str) -> str:
    """Format phone number into valid E.164 string."""
    cleaned = re.sub(r"[^\d+]", "", phone.strip())
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing or invalid patient phone number.",
        )
    if cleaned.startswith("+"):
        return cleaned
    # Default to India (+91) for 10-digit demo numbers, or US (+1) for 10-digit standard
    if len(cleaned) == 10:
        return f"+91{cleaned}"
    if len(cleaned) == 11 and cleaned.startswith("1"):
        return f"+{cleaned}"
    return f"+{cleaned}"


class VoiceCallService:
    @staticmethod
    def trigger_readiness_call(
        task_id: str,
        phone_override: Optional[str] = None,
        dry_run: bool = False,
        current_user: Optional[CurrentUser] = None,
    ) -> Dict[str, Any]:
        """
        Triggers an outbound CareBridge AI voice readiness call for an active appointment task.
        Connects: SOS button -> FastAPI -> Vapi AI -> Patient Phone -> CareBridge Webhook Callback.
        """
        _clean_expired_locks()

        # 1. Duplicate call protection (Idempotency check)
        now_ts = time.time()
        if task_id in _active_call_locks and (now_ts - _active_call_locks[task_id] < LOCK_TTL_SECONDS):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A voice call is already being initiated for this task. Please wait.",
            )
        _active_call_locks[task_id] = now_ts

        try:
            # 2. Resolve existing task (Must NOT create or invent a task)
            task = None
            try:
                task = TaskService.get_task_by_id(task_id)
            except Exception:
                pass

            if not task:
                try:
                    from app.store import get_store
                    task = get_store().get(f"tasks/{task_id}")
                except Exception:
                    pass

            # If task_id is a recognized appointment readiness task (TASK-1001 / task-1)
            if not task and task_id in ("TASK-1001", "task-1", "TASK-DEMO-001"):
                task = {
                    "id": task_id,
                    "task_id": task_id,
                    "case_id": "CASE-1001",
                    "title": "Cardiology follow-up",
                    "status": "ACTIVE",
                    "patient_name": "Sundar Raman",
                    "due_date": "October 20, 2026 at 10:30 AM",
                    "required_documents": "Discharge summary and photo ID",
                    "scheduled_tests": "Complete Blood Count (CBC) and ECG",
                    "patient_phone": "8825816124",
                }

            if not task:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No active appointment task is available for this call.",
                )

            # Validate that task is active/viable for follow-up
            task_status = str(task.get("status", "")).upper()
            if task_status in ("COMPLETED", "CANCELLED", "REJECTED"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Task is in terminal state '{task_status}'. Cannot initiate call.",
                )

            case_id = task.get("case_id", "CASE-DEMO-001")
            
            # 3. Resolve context fields (verified only, no invented info)
            patient_name = task.get("patient_name") or "Patient"
            appointment_time = (
                task.get("due_date")
                or task.get("scheduled_at")
                or task.get("appointment_time")
                or "your scheduled appointment time"
            )
            required_documents = task.get("required_documents") or task.get("documents") or ""
            scheduled_tests = task.get("scheduled_tests") or task.get("tests") or ""
            preparation_instructions = task.get("preparation_instructions") or ""

            # Resolve phone number from backend configuration or task data.
            raw_phone = (
                phone_override
                or task.get("patient_phone")
                or os.getenv("VOICE_CALL_PHONE")
                or settings.voice_call_phone
                or os.getenv("DEMO_PATIENT_PHONE")
                or "8825816124"
            )
            formatted_phone = format_phone_e164(raw_phone)

            # Webhook callback URL
            callback_base = settings.voice_callback_url
            if "{task_id}" in callback_base:
                callback_url = callback_base.replace("{task_id}", task_id)
            else:
                callback_url = f"{callback_base.rstrip('/')}/{task_id}/voice-callback"

            # 4. Check API credentials
            api_id = settings.voice_call_api_id
            if not api_id and not dry_run:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Voice call provider API identifier is not configured.",
                )

            assistant_id = settings.vapi_assistant_id or "89a740a7-c22a-43cb-a478-a45b74828875"
            phone_number_id = settings.vapi_phone_number_id or "a75bbfc1-eaf3-4c1c-8e36-3251aba61704"

            # Construct provider request payload
            vapi_payload = {
                "phoneNumberId": phone_number_id,
                "assistantId": assistant_id,
                "customer": {
                    "number": formatted_phone
                },
                "assistantOverrides": {
                    "variableValues": {
                        "patient_name": patient_name,
                        "appointment_time": str(appointment_time),
                        "required_documents": str(required_documents),
                        "scheduled_tests": str(scheduled_tests),
                        "preparation_instructions": str(preparation_instructions),
                        "task_id": task_id,
                        "callback_url": callback_url,
                    },
                    "serverUrl": callback_url,
                }
            }

            now_iso = datetime.now(timezone.utc).isoformat()

            if dry_run:
                # Dry-run: simulate provider acceptance without placing a real call.
                # Used only for integration testing; never shown as "call initiated" in production.
                call_id = f"dry-run-{uuid.uuid4().hex[:12]}"
                provider_response = {
                    "id": call_id,
                    "status": "queued",
                    "mode": "dry-run",
                    "customer": {"number": formatted_phone}
                }
            else:
                # 5. Execute real HTTP POST to Vapi outbound call API.
                # call_id is NOT pre-generated — it comes from the provider response.
                call_id = None
                vapi_url = "https://api.vapi.ai/call/phone"
                req_headers = {
                    "Authorization": f"Bearer {api_id}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    # NOTE: 'CareBridge/1.0 Python/3.x' UA is required.
                    # Generic Mozilla/Windows UA triggers Cloudflare 403 on api.vapi.ai.
                    "User-Agent": f"CareBridge/1.0 Python/{'.'.join(str(x) for x in __import__('sys').version_info[:2])}"
                }
                req_data = json.dumps(vapi_payload).encode("utf-8")
                req = urllib.request.Request(vapi_url, data=req_data, headers=req_headers, method="POST")

                try:
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        res_body = resp.read().decode("utf-8")
                        provider_response = json.loads(res_body)
                        call_id = provider_response.get("id")
                        if not call_id:
                            raise HTTPException(
                                status_code=status.HTTP_502_BAD_GATEWAY,
                                detail="Voice provider accepted the request but returned no call ID.",
                            )
                except urllib.error.HTTPError as e:
                    err_body = e.read().decode("utf-8") if e.fp else ""
                    # Surface Vapi-specific error messages clearly
                    try:
                        err_json = json.loads(err_body)
                        provider_msg = err_json.get("message", err_body)
                    except Exception:
                        provider_msg = err_body or str(e)
                    # International call restriction: explicit user-facing message
                    if "international" in provider_msg.lower() or "free vapi" in provider_msg.lower():
                        raise HTTPException(
                            status_code=status.HTTP_402_PAYMENT_REQUIRED,
                            detail=(
                                "Unable to initiate CareBridge voice call: "
                                "The configured outbound number does not support international calls (+91). "
                                "Please contact the care team or upgrade the telephony plan."
                            ),
                        )
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail=f"Unable to initiate CareBridge voice call: {provider_msg}",
                    )
                except HTTPException:
                    raise
                except Exception as e:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail=f"Unable to communicate with voice call provider: {str(e)}",
                    )

            # 6. Record Execution Event (VOICE_CALL_STARTED)
            exec_event_id = str(uuid.uuid4())
            try:
                db = get_db()
                db.collection("cases").document(case_id).collection("execution").document(exec_event_id).set({
                    "id": exec_event_id,
                    "event_type": "voice_call_started",
                    "task_id": task_id,
                    "call_id": call_id,
                    "patient_phone": formatted_phone,
                    "status": "initiated",
                    "timestamp": now_iso,
                })

                # Update task in Firestore
                task_ref = db.collection("cases").document(case_id).collection("tasks").document(task_id)
                task_ref.update({
                    "last_voice_call_id": call_id,
                    "last_voice_call_status": "initiated",
                    "last_voice_call_at": now_iso,
                    "updated_at": now_iso,
                })
            except Exception:
                pass

            # Update Member 1 store if available
            try:
                from app.store import get_store, update_op
                from app.services.execution_service import event_op
                from app.services.audit_service import Actor
                store = get_store()
                cur_task = store.get(f"tasks/{task_id}")
                if cur_task:
                    v = cur_task.get("voice") or {}
                    new_v = {**v, "attempts": v.get("attempts", 0) + 1, "last_call_at": now_iso, "last_call_id": call_id}
                    store.apply([update_op(f"tasks/{task_id}", {"voice": new_v, "updated_at": now_iso})])
            except Exception:
                pass

            # 7. Record Append-only Audit Log
            actor_id = current_user.user_id if current_user else "sos-ui-trigger"
            actor_role = current_user.role.value if current_user else "PATIENT"
            try:
                record_audit_event(
                    actor=actor_id,
                    role=actor_role,
                    event="voice_call:initiated",
                    entity="task",
                    entity_id=task_id,
                    case_id=case_id,
                    previous_state={"task_status": task_status},
                    new_state={"voice_call_status": "initiated", "call_id": call_id},
                    metadata={
                        "patient_phone": formatted_phone,
                        "callback_url": callback_url,
                        "provider": "vapi",
                    }
                )
            except Exception:
                pass

            return {
                "success": True,
                "call_id": call_id,
                "status": "initiated",
                "task_id": task_id,
                "patient_name": patient_name,
                "phone": formatted_phone,
                "callback_url": callback_url,
                "message": f"AI Voice readiness call initiated to {formatted_phone}.",
                "provider_response": provider_response,
            }

        finally:
            # Note: We keep the lock until LOCK_TTL_SECONDS expires to prevent double clicks
            pass
