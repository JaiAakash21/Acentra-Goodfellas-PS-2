from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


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
    reviewer_id: Optional[str] = "reviewer-01"
    reviewer_role: Optional[str] = "REVIEWER"


class ReviewResolution(BaseModel):
    decision: ReviewStatus
    reviewer_notes: Optional[str] = None
    clinical_rationale: Optional[str] = None
    modification_instructions: Optional[str] = None


# Alias for backwards compatibility
ReviewDecision = ReviewResolution


class ReviewRead(ReviewBase):
    id: str
    reviewer_id: Optional[str] = None
    reviewer_role: Optional[str] = None
    status: ReviewStatus = ReviewStatus.PENDING
    created_at: str
    updated_at: str
    resolved_at: Optional[str] = None
    resolution_details: Optional[Dict[str, Any]] = None
