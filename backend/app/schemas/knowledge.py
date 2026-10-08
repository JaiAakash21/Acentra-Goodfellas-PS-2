from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class KnowledgeBase(BaseModel):
    title: str
    category: str  # medication, clinical_context, warning_sign, follow_up, timeline, safety_rule
    description: str
    
    # Document ID / references in Firestore linking related entities
    linked_medication_ids: List[str] = Field(default_factory=list)
    linked_clinical_context_ids: List[str] = Field(default_factory=list)
    linked_warning_sign_ids: List[str] = Field(default_factory=list)
    linked_followup_ids: List[str] = Field(default_factory=list)
    linked_timeline_ids: List[str] = Field(default_factory=list)
    approved_safety_rule_ids: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class KnowledgeCreate(KnowledgeBase):
    pass


class KnowledgeUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    linked_medication_ids: Optional[List[str]] = None
    linked_clinical_context_ids: Optional[List[str]] = None
    linked_warning_sign_ids: Optional[List[str]] = None
    linked_followup_ids: Optional[List[str]] = None
    linked_timeline_ids: Optional[List[str]] = None
    approved_safety_rule_ids: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class KnowledgeRead(KnowledgeBase):
    id: str
    created_at: str
    updated_at: str
