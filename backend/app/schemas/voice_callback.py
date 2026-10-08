from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class VoiceCallbackOutcome(str, Enum):
    CONFIRMED = "CONFIRMED"
    NO_ANSWER = "NO_ANSWER"
    ADMIN_BLOCKER = "ADMIN_BLOCKER"
    CLINICAL_QUESTION = "CLINICAL_QUESTION"
    RESCHEDULE_REQUEST = "RESCHEDULE_REQUEST"
    DECLINED = "DECLINED"


class VoiceCallbackPayload(BaseModel):
    call_id: Optional[str] = None
    outcome: VoiceCallbackOutcome
    patient_phone: Optional[str] = None
    duration_seconds: Optional[int] = 0
    transcript_summary: Optional[str] = None
    patient_notes: Optional[str] = None
    escalation_reason: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class VoiceCallbackResponse(BaseModel):
    acknowledged: bool = True
    task_id: str
    case_id: str
    new_task_status: str
    needs_review: bool = False
    message: str
