from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import DateType, InstructionType, IntegrityStatus, LintStatus, Priority, SafetyStatus, TaskStatus


class Evidence(BaseModel):
    document_id: str | None = None
    page: int | None = None
    section: str | None = None
    line_start: int | None = None
    line_end: int | None = None
    source_text: str = Field(min_length=1)  # evidence-bound: a task cannot exist without it


class GraphLinks(BaseModel):
    instruction_id: str
    medication_ids: list[str] = []
    warning_sign_ids: list[str] = []
    provider_match_ids: list[str] = []


class VoiceState(BaseModel):
    enabled: bool = True
    last_call_status: str | None = None
    last_call_at: Any = None
    last_outcome: str | None = None
    last_call_id: str | None = None
    attempts: int = 0
    processed_call_ids: list[str] = []


class Task(BaseModel):
    task_id: str
    case_id: str
    patient_id: str
    instruction_id: str
    type: InstructionType
    title: str
    description: str
    original_text: str
    patient_friendly_text: str
    translated_text: str | None = None
    status: TaskStatus = TaskStatus.INGEST
    lint_status: LintStatus
    safety_status: SafetyStatus
    integrity_status: IntegrityStatus = IntegrityStatus.PASS
    reason_codes: list[str] = []
    priority: Priority = Priority.NORMAL
    owner: str = "PATIENT"
    due_at: Any = None
    due_date_type: DateType = DateType.NONE
    relative_days: int | None = None
    evidence: Evidence
    graph_links: GraphLinks
    voice: VoiceState = VoiceState()
    review_id: str | None = None


class TaskPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: TaskStatus | None = None
    priority: Priority | None = None
    translated_text: str | None = Field(None, max_length=2000)
    notes: str | None = Field(None, max_length=1000)
