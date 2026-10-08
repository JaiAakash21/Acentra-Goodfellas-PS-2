from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel


class CallStatus(str, Enum):
    QUEUED = "queued"
    RINGING = "ringing"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    BUSY = "busy"
    NO_ANSWER = "no_answer"


class VoiceCallbackPayload(BaseModel):
    call_id: str
    case_id: str
    task_id: Optional[str] = None
    patient_phone: str
    status: CallStatus
    duration_seconds: Optional[int] = 0
    transcript_summary: Optional[str] = None
    patient_confirmed_appointment: Optional[bool] = None
    needs_coordinator_escalation: bool = False
    metadata: Dict[str, Any] = {}


class VoiceCallbackResponse(BaseModel):
    acknowledged: bool = True
    message: str = "Voice callback processed successfully"
    escalation_triggered: bool = False
