from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import WorkflowState
from app.schemas.instruction import InstructionCandidate


class CaseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    patient_id: str = Field(pattern=r"^[A-Za-z0-9_-]{3,40}$")
    coordinator_id: str | None = None  # ADMIN may assign; coordinators are always self-assigned
    title: str = Field("Post-discharge follow-up plan", max_length=200)
    summary: str | None = Field(None, max_length=1000)
    language: str = Field("en", pattern=r"^[a-z]{2}(-[A-Za-z]{2})?$")
    filename: str = Field("discharge_summary.pdf", max_length=200)
    storage_uri: str | None = Field(None, max_length=500)
    checksum: str | None = Field(None, max_length=128)
    page_count: int = Field(1, ge=1, le=500)
    # Synthetic text only. Treated strictly as DATA, never as instructions to the system.
    document_text: str | None = Field(None, max_length=60_000)


class ExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Optional: supply text to extract, or ready-made candidates from the AI service (Member 2).
    document_text: str | None = Field(None, max_length=60_000)
    instructions: list[InstructionCandidate] | None = Field(None, max_length=100)


class Case(BaseModel):
    case_id: str
    patient_id: str
    coordinator_id: str | None
    status: str = "PROCESSING"
    document_id: str
    workflow_state: WorkflowState = WorkflowState.INGEST
    title: str
    summary: str | None = None
    language: str = "en"
    task_count: int = 0
    pending_task_count: int = 0
    completed_task_count: int = 0
    review_task_count: int = 0
    rejected_task_count: int = 0
    blocked_instruction_count: int = 0
