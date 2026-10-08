from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ExecutionSummaryRead(BaseModel):
    case_id: str
    patient_id: str
    discharge_date: Optional[str] = None
    
    # Task Counts
    total_tasks: int = 0
    pending: int = 0
    completed: int = 0
    needs_review: int = 0
    
    # Detailed Categorical Histories
    appointment_history: List[Dict[str, Any]] = Field(default_factory=list)
    reminder_call_outcomes: List[Dict[str, Any]] = Field(default_factory=list)
    reviewer_resolutions: List[Dict[str, Any]] = Field(default_factory=list)
    chronological_execution_history: List[Dict[str, Any]] = Field(default_factory=list)
    
    metadata: Dict[str, Any] = Field(default_factory=dict)
