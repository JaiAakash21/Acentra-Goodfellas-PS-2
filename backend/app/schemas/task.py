from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional, Union, List
<<<<<<< HEAD
from pydantic import BaseModel, ConfigDict, Field, field_validator
=======
from pydantic import BaseModel, ConfigDict, Field
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

from app.models.enums import DateType, InstructionType, IntegrityStatus, LintStatus, Priority, SafetyStatus
import app.models.enums as m1_enums


class TaskStatus(str, Enum):
    # Member 4 API values
    PENDING = "pending"
    PENDING_REVIEW = "pending_review"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    # Member 1 state machine values
    INGEST = "INGEST"
    VALIDATING = "VALIDATING"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    APPROVED = "APPROVED"
    ACTIVE = "ACTIVE"
    REJECTED = "REJECTED"
    ESCALATED = "ESCALATED"
<<<<<<< HEAD
    # Member 1 terminal state (name taken by the Member 4 value above)
    M1_COMPLETED = "COMPLETED"
=======
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65


class TaskBase(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    description: Optional[str] = None
    category: str = "general"
    requires_human_review: bool = True
    is_clinical: bool = True
    assigned_role: Optional[str] = "coordinator"
    due_date: Optional[str] = None


class TaskCreate(TaskBase):
    case_id: Optional[str] = None


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    status: Optional[TaskStatus] = None
    requires_human_review: Optional[bool] = None
    assigned_role: Optional[str] = None
    due_date: Optional[str] = None

<<<<<<< HEAD
    @field_validator("status", mode="before")
    @classmethod
    def normalize_status_case(cls, v: Any) -> Any:
        """Accept either vocabulary case-insensitively ('COMPLETED' == 'completed').

        The web UI sends its own uppercase vocabulary (COMPLETED, PENDING, ...) while
        Member 4 stores lowercase and Member 1 stores uppercase states. First match in
        enum definition order wins, so lowercase Member 4 values stay canonical.
        Unknown values fall through to enum validation (still a 422).
        """
        if isinstance(v, str):
            needle = v.strip().lower()
            for member in TaskStatus:
                if member.value.lower() == needle:
                    return member.value
        return v

=======
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

class TaskRead(TaskBase):
    id: str
    case_id: str
    status: TaskStatus
    created_at: Union[datetime, str]
    updated_at: Union[datetime, str]

    model_config = ConfigDict(from_attributes=True, extra="ignore")


class Evidence(BaseModel):
    model_config = ConfigDict(extra="ignore")

    document_id: str | None = None
    page: int | None = None
    section: str | None = None
    line_start: int | None = None
    line_end: int | None = None
    source_text: str = Field(min_length=1)  # evidence-bound: a task cannot exist without it


class GraphLinks(BaseModel):
    model_config = ConfigDict(extra="ignore")

    instruction_id: str
    medication_ids: list[str] = []
    warning_sign_ids: list[str] = []
    provider_match_ids: list[str] = []


class VoiceState(BaseModel):
    model_config = ConfigDict(extra="ignore")

    enabled: bool = True
    last_call_status: str | None = None
    last_call_at: Any = None
    last_outcome: str | None = None
    last_call_id: str | None = None
    attempts: int = 0
    processed_call_ids: list[str] = []


class Task(BaseModel):
    model_config = ConfigDict(extra="ignore")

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
    status: Any = m1_enums.TaskStatus.INGEST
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
    model_config = ConfigDict(extra="ignore")

    status: Any | None = None
    priority: Priority | None = None
    translated_text: str | None = Field(None, max_length=2000)
    notes: str | None = Field(None, max_length=1000)
