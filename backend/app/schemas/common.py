"""Shared response shapes."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")

SYNTHETIC_NOTICE = (
    "All patient, provider and facility records in CareBridge are synthetic."
)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int

    @property
    def has_more(self) -> bool:
        return self.offset + len(self.items) < self.total


class MessageResponse(BaseModel):
    message: str


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    instruction_id: int
    document_id: int
    quote: str
    page_number: int | None = None
    section_label: str | None = None
    char_start: int | None = None
    char_end: int | None = None
    validation_status: str
    validation_note: str | None = None


class InstructionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    case_id: int
    instruction_type: str
    status: str
    title: str
    raw_text: str
    model_confidence: float | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    resolved_date: date | None = None
    resolved_time: time | None = None
    original_date_text: str | None = None
    date_resolution_method: str
    date_resolution_note: str | None = None
    requires_review: bool
    review_reason: str | None = None
    review_reason_codes: list[str] | None = None
    simplified_text: dict[str, str] | None = None
    section_label: str | None = None
    page_number: int | None = None
    evidence: list[EvidenceResponse] = Field(default_factory=list)


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    case_id: int
    patient_id: int
    instruction_id: int | None = None
    task_type: str
    title: str
    description: str
    patient_friendly_text: dict[str, str] | None = None
    due_date: date | None = None
    due_time: time | None = None
    timezone: str
    recurrence: str
    recurrence_start_date: date | None = None
    recurrence_end_date: date | None = None
    occurrence_slots: list[str] | None = None
    priority: str
    status: str
    requires_review: bool
    is_active: bool
    activated_at: datetime | None = None
    created_by_agent: str | None = None


class OccurrenceResponse(BaseModel):
    task_id: int
    occurrence_key: str
    occurrence_date: date
    slot_index: int
    scheduled_time: time | None = None
    is_completed: bool
    completed_at: datetime | None = None
    title: str
    task_type: str
    priority: str
    patient_friendly_text: dict[str, str] | None = None
    description: str
    instruction_id: int | None = None


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    case_id: int | None = None
    hospital_id: int
    patient_id: int | None = None
    instruction_id: int | None = None
    agent_run_id: int | None = None
    source: str
    status: str
    review_reason: str
    reason_codes: list[str]
    triggered_rule: str | None = None
    source_evidence_quote: str | None = None
    extracted_value: dict[str, Any] | None = None
    reviewer_user_id: int | None = None
    decided_at: datetime | None = None
    decision_notes: str | None = None
    reviewer_edits: dict[str, Any] | None = None
    assigned_date: date | None = None
    assigned_date_reason: str | None = None
    clarification_request: str | None = None
    created_at: datetime
    instruction: InstructionResponse | None = None


class AgentRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    run_uid: str
    case_id: int
    document_id: int | None = None
    status: str
    stage: str
    error_category: str
    error_message: str | None = None
    extraction_engine: str
    model_name: str | None = None
    attempt_count: int
    instructions_extracted: int
    instructions_safe: int
    instructions_flagged: int
    tasks_created: int
    started_at: datetime | None = None
    finished_at: datetime | None = None
    stage_history: list[dict[str, Any]] | None = None
    progress: dict[str, Any] | None = None


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    action: str
    actor_user_id: int | None = None
    actor_role: str | None = None
    actor_label: str | None = None
    hospital_id: int | None = None
    patient_id: int | None = None
    object_type: str | None = None
    object_id: str | None = None
    summary: str
    meta: dict[str, Any] | None = None
    correlation_id: str | None = None
    success: bool


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    notification_type: str
    title: str
    body: str
    channel: str
    delivery_status: str
    delivery_error: str | None = None
    case_id: int | None = None
    task_id: int | None = None
    read_at: datetime | None = None
    created_at: datetime
