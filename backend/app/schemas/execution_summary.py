from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class TaskExecutionStatus(BaseModel):
    task_id: str
    title: str
    category: str
    status: str
    requires_human_review: bool
    review_status: Optional[str] = None


class ExecutionSummaryRead(BaseModel):
    case_id: str
    patient_id: str
    status: str
    total_tasks: int
    pending_review_count: int
    approved_count: int
    completed_count: int
    tasks: List[TaskExecutionStatus]
    last_orchestration_run: Optional[datetime] = None
    metadata: Dict[str, Any] = {}
