from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional, Dict, List
from pydantic import BaseModel, ConfigDict, Field, model_validator

import app.models.enums as m1_enums


class ReviewStatus(str, Enum):
    # Member 4 API values
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    MODIFIED = "modified"
    # Member 1 values
    EDITED = "EDITED"
    ESCALATED = "ESCALATED"


class ReviewBase(BaseModel):
    model_config = ConfigDict(extra="ignore")

    case_id: str
    task_id: Optional[str] = None
    clinical_rationale: Optional[str] = None
    reviewer_notes: Optional[str] = None


class ReviewCreate(ReviewBase):
    reviewer_id: Optional[str] = "reviewer-01"
    reviewer_role: Optional[str] = "REVIEWER"


class ReviewResolution(BaseModel):
    model_config = ConfigDict(extra="ignore")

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

    model_config = ConfigDict(extra="ignore")


EDITABLE_FIELDS = {"title", "description", "patient_friendly_text"}


class Review(BaseModel):
    model_config = ConfigDict(extra="ignore")

    review_id: str
    case_id: str
    task_id: str | None = None
    instruction_id: str
    reason: str
    reason_codes: list[str] = []
    original_text: str
    source: dict
    ai_interpretation: str | None = None
    confidence: float | None = None
    status: Any = m1_enums.ReviewStatus.PENDING
    reviewer_id: str | None = None
    resolution: dict | None = None


class ReviewResolve(BaseModel):
    model_config = ConfigDict(extra="ignore")

    action: m1_enums.ReviewAction
    reviewer_id: str | None = None  # accepted for contract compatibility; identity comes from auth
    notes: str | None = Field(None, max_length=1000)
    edited_fields: dict[str, str] | None = None

    @model_validator(mode="after")
    def _check(self):
        if self.action == m1_enums.ReviewAction.EDIT:
            if not self.edited_fields:
                raise ValueError("edited_fields is required for EDIT")
            bad = set(self.edited_fields) - EDITABLE_FIELDS
            if bad:
                raise ValueError(f"fields not editable: {sorted(bad)}; allowed: {sorted(EDITABLE_FIELDS)}")
            if any(not v.strip() or len(v) > 2000 for v in self.edited_fields.values()):
                raise ValueError("edited values must be non-empty and <= 2000 chars")
        elif self.edited_fields:
            raise ValueError("edited_fields is only valid with action EDIT")
        return self
