from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import CallStatus, VoiceOutcome


class VoiceCallback(BaseModel):
    model_config = ConfigDict(extra="forbid")

    call_id: str = Field(pattern=r"^[A-Za-z0-9_-]{3,64}$")
    status: CallStatus
    outcome: VoiceOutcome
    patient_response: str | None = Field(None, max_length=500)
    language: str = Field("ta", pattern=r"^[a-z]{2}(-[A-Za-z]{2})?$")
    timestamp: datetime | None = None
