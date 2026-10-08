from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import DateType, InstructionType, IntegrityStatus, LintStatus, SafetyStatus


class Source(BaseModel):
    page: int | None = Field(None, ge=1)
    section: str | None = Field(None, max_length=120)
    line_start: int | None = Field(None, ge=1)
    line_end: int | None = Field(None, ge=1)
    text: str = Field(min_length=1, max_length=2000)


class Medication(BaseModel):
    name: str | None = Field(None, max_length=120)
    dose: str | None = Field(None, max_length=60)
    frequency: str | None = Field(None, max_length=80)
    duration: str | None = Field(None, max_length=60)


class InstructionCandidate(BaseModel):
    """What an extractor (rule-based OR Member 2's LLM) must produce.

    Strictly validated BEFORE persistence: unknown fields are rejected so model output can never
    smuggle extra data into Firestore, and document text is only ever treated as data.
    """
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
    task_recommendation: str  # CREATE_TASK | REVIEW_REQUIRED | NO_TASK
    task_id: str | None = None
    warning_sign_ids: list[str] = []
    extractor: str = "unknown"
