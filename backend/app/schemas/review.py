from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ReviewAction, ReviewStatus

EDITABLE_FIELDS = {"title", "description", "patient_friendly_text"}


class Review(BaseModel):
    review_id: str
    case_id: str
    task_id: str | None = None
    instruction_id: str
    reason: str
    reason_codes: list[str]
    original_text: str
    source: dict
    ai_interpretation: str | None = None
    confidence: float | None = None
    status: ReviewStatus = ReviewStatus.PENDING
    reviewer_id: str | None = None
    resolution: dict | None = None


class ReviewResolve(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: ReviewAction
    reviewer_id: str | None = None  # accepted for contract compatibility; identity comes from auth
    notes: str | None = Field(None, max_length=1000)
    edited_fields: dict[str, str] | None = None

    @model_validator(mode="after")
    def _check(self):
        if self.action == ReviewAction.EDIT:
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
