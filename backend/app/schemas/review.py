from datetime import datetime
from typing import Optional
from enum import Enum
from pydantic import BaseModel, ConfigDict


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    MODIFIED = "modified"


class ReviewBase(BaseModel):
    case_id: str
    task_id: Optional[str] = None
    clinical_rationale: Optional[str] = None
    reviewer_notes: Optional[str] = None


class ReviewCreate(ReviewBase):
    reviewer_id: str
    reviewer_role: str = "clinician"


class ReviewDecision(BaseModel):
    decision: ReviewStatus
    reviewer_notes: Optional[str] = None
    clinical_rationale: Optional[str] = None
    modification_instructions: Optional[str] = None


class ReviewRead(ReviewBase):
    id: str
    reviewer_id: str
    reviewer_role: str
    status: ReviewStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
