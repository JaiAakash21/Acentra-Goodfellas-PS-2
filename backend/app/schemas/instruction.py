from typing import Optional, Dict, Any, Union
from datetime import datetime
from pydantic import BaseModel, Field


class InstructionBase(BaseModel):
    title: str
    text: str
    category: str = "general"  # medication, warning_signs, follow_up, activity, diet
    source_document: Optional[str] = None  # e.g., "discharge_summary_v1.pdf"
    evidence_text: Optional[str] = None    # Direct quoted clinical text
    confidence_score: Optional[float] = 1.0
    requires_human_review: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


class InstructionCreate(InstructionBase):
    pass


class InstructionUpdate(BaseModel):
    title: Optional[str] = None
    text: Optional[str] = None
    category: Optional[str] = None
    source_document: Optional[str] = None
    evidence_text: Optional[str] = None
    confidence_score: Optional[float] = None
    requires_human_review: Optional[bool] = None
    metadata: Optional[Dict[str, Any]] = None


class InstructionRead(InstructionBase):
    id: str
    case_id: str
    created_at: Union[datetime, str]
    updated_at: Union[datetime, str]
