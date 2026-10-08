from typing import Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, Query
from backend.app.services.voice_call_service import VoiceCallService
from backend.app.security.auth import get_current_user, CurrentUser

router = APIRouter(tags=["Voice Call Trigger"])


class VoiceCallTriggerRequest(BaseModel):
    phone: Optional[str] = Field(None, description="Patient phone number override (e.g. 8825816124 for demo)")
    dry_run: Optional[bool] = Field(False, description="Validate request without triggering telephony call")


class VoiceCallTriggerResponse(BaseModel):
    success: bool
    call_id: str
    status: str
    task_id: str
    patient_name: str
    phone: str
    callback_url: str
    message: str


@router.post(
    "/tasks/{task_id}/voice-call",
    response_model=VoiceCallTriggerResponse,
    summary="Trigger outbound CareBridge AI readiness voice call from SOS button",
)
def trigger_voice_call(
    task_id: str,
    body: Optional[VoiceCallTriggerRequest] = None,
    dry_run: bool = Query(False, description="Dry run mode without actual outbound call"),
    current_user: Optional[CurrentUser] = Depends(get_current_user),
):
    """
    Initiates an outbound AI voice call for the specified appointment/readiness task.
    Secures API credentials on backend; prevents duplicate calls; resolves context;
    logs execution event and audit record.
    """
    phone_override = body.phone if body else None
    is_dry_run = dry_run or (body.dry_run if body else False)

    result = VoiceCallService.trigger_readiness_call(
        task_id=task_id,
        phone_override=phone_override,
        dry_run=is_dry_run,
        current_user=current_user,
    )
    return VoiceCallTriggerResponse(
        success=result["success"],
        call_id=result["call_id"],
        status=result["status"],
        task_id=result["task_id"],
        patient_name=result["patient_name"],
        phone=result["phone"],
        callback_url=result["callback_url"],
        message=result["message"],
    )
