from __future__ import annotations

from datetime import datetime, date
from typing import Optional, Union, List, Any
from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import DateType, InstructionType, IntegrityStatus, LintStatus, SafetyStatus


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int | None = Field(None, ge=1)
    section: str | None = Field(None, max_length=120)
    line_start: int | None = Field(None, ge=1)
    line_end: int | None = Field(None, ge=1)
    text: str = Field(min_length=1, max_length=2000)


class Medication(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(None, max_length=120)
    dose: str | None = Field(None, max_length=60)
    frequency: str | None = Field(None, max_length=80)
    duration: str | None = Field(None, max_length=60)


class InstructionCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: InstructionType
    title: str = Field(min_length=1, max_length=200)
    original_text: str = Field(min_length=1, max_length=2000)
    patient_friendly_text: str | None = Field(None, max_length=2000)
    translated_text: str | None = Field(None, max_length=2000)
    source: Source
    date_type: DateType = DateType.NONE
    relative_days: int | None = Field(None, ge=1, le=730)
    due_date: date | None = None
    medication: Medication | None = None
    clinical_reason: str | None = Field(None, max_length=500)
    confidence: float = Field(ge=0, le=1)


class Instruction(InstructionCandidate):
    model_config = ConfigDict(extra="allow")
    instruction_id: str
    case_id: str
    lint_status: LintStatus
    reason_codes: list[str] = []
    reasons: list[str] = []
    safety_status: SafetyStatus
    integrity_status: IntegrityStatus = IntegrityStatus.PASS
    task_recommendation: str = "CREATE_TASK"
    task_id: str | None = None
    warning_sign_ids: list[str] = []
    extractor: str = "unknown"


# Member 4 API Schemas
class InstructionBase(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    text: str
    category: str = "general"
    source_document: Optional[str] = None
    evidence_text: Optional[str] = None
    confidence_score: Optional[float] = 1.0
    requires_human_review: Optional[bool] = False


class InstructionCreate(InstructionBase):
    pass


class InstructionUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: Optional[str] = None
    text: Optional[str] = None
    category: Optional[str] = None
    source_document: Optional[str] = None
    evidence_text: Optional[str] = None
    confidence_score: Optional[float] = None
    requires_human_review: Optional[bool] = None


class InstructionRead(InstructionBase):
    id: str
    case_id: str
    created_at: Union[datetime, str]
    updated_at: Union[datetime, str]

    model_config = ConfigDict(from_attributes=True, extra="ignore")
