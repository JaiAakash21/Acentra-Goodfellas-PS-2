from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from backend.app.db.session import get_db
from backend.app.schemas.voice_callback import VoiceCallbackPayload, VoiceCallbackResponse
from backend.app.integrations.voice_callback import voice_service
from backend.app.security.auth import get_current_user, CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.security.audit_context import record_audit_event

router = APIRouter(prefix="/voice-callback", tags=["Voice Callback"])


@router.post("", response_model=VoiceCallbackResponse, summary="Receive incoming telephony callback results")
def handle_voice_callback(
    payload: VoiceCallbackPayload,
    db: Session = Depends(get_db),
):
    """
    Webhook endpoint receiving automated call completion statuses.
    Maintained by Member 4.
    """
    result = voice_service.process_incoming_callback(payload.model_dump())
    return VoiceCallbackResponse(
        acknowledged=result.get("processed", True),
        message="Voice callback handled",
        escalation_triggered=result.get("escalation_required", False),
    )


@router.post("/initiate", summary="Trigger automated follow-up check-in call")
def initiate_call(
    case_id: str,
    patient_phone: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.CLINICIAN, Role.COORDINATOR])),
):
    """
    Initiates an automated post-discharge voice check-in.
    """
    result = voice_service.initiate_followup_call(
        case_id=case_id,
        patient_phone=patient_phone,
        context={"initiated_by": current_user.user_id},
    )
    record_audit_event(
        db=db,
        user=current_user,
        action="voice_call:initiate",
        resource_type="case",
        resource_id=case_id,
        details=f"Initiated automated check-in call to {patient_phone}",
    )
    return result
