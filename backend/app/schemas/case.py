from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional, Union, List, Any
from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import WorkflowState
from backend.app.schemas.instruction import InstructionCandidate


class CaseStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    REVIEW_REQUIRED = "review_required"
    APPROVED = "approved"
    PUBLISHED = "published"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CaseBase(BaseModel):
    model_config = ConfigDict(extra="ignore")

    patient_id: str = Field(pattern=r"^[A-Za-z0-9_-]{3,40}$")
    synthetic_mrn: Optional[str] = "MRN-0000"
    patient_name: Optional[str] = None
    hospital_name: Optional[str] = None
    primary_diagnosis: Optional[str] = None
    summary: Optional[str] = None
    coordinator_id: Optional[str] = None
    assigned_coordinator_id: Optional[str] = None
    discharge_date: Optional[str] = None
    title: str = Field("Post-discharge follow-up plan", max_length=200)
    language: str = Field("en", pattern=r"^[a-z]{2}(-[A-Za-z]{2})?$")
    filename: str = Field("discharge_summary.pdf", max_length=200)
    storage_uri: Optional[str] = Field(None, max_length=500)
    checksum: Optional[str] = Field(None, max_length=128)
    page_count: int = Field(1, ge=1, le=500)
    document_text: Optional[str] = Field(None, max_length=60_000)


class CaseCreate(CaseBase):
    pass


class CaseUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    status: Optional[CaseStatus] = None
    primary_diagnosis: Optional[str] = None
    summary: Optional[str] = None
    assigned_coordinator_id: Optional[str] = None
    discharge_date: Optional[str] = None


class CaseRead(CaseBase):
    id: str
    status: CaseStatus
    created_at: Union[datetime, str]
    updated_at: Union[datetime, str]

    model_config = ConfigDict(from_attributes=True, extra="ignore")


class ExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_text: Optional[str] = Field(None, max_length=60_000)
    instructions: Optional[list[InstructionCandidate]] = Field(None, max_length=100)


class Case(BaseModel):
    model_config = ConfigDict(extra="ignore")

    case_id: str
    patient_id: str
    coordinator_id: Optional[str] = None
    status: str = "PROCESSING"
    document_id: str
    workflow_state: WorkflowState = WorkflowState.INGEST
    title: str = "Post-discharge follow-up plan"
    summary: Optional[str] = None
    language: str = "en"
    task_count: int = 0
    pending_task_count: int = 0
    completed_task_count: int = 0
    review_task_count: int = 0
    rejected_task_count: int = 0
    blocked_instruction_count: int = 0
