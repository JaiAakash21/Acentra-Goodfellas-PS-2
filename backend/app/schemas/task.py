from datetime import datetime
from typing import Optional, Union
from enum import Enum
from pydantic import BaseModel, ConfigDict


class TaskStatus(str, Enum):
    PENDING = "pending"
    PENDING_REVIEW = "pending_review"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskBase(BaseModel):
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
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    status: Optional[TaskStatus] = None
    requires_human_review: Optional[bool] = None
    assigned_role: Optional[str] = None
    due_date: Optional[str] = None


class TaskRead(TaskBase):
    id: str
    case_id: str
    status: TaskStatus
    created_at: Union[datetime, str]
    updated_at: Union[datetime, str]

    model_config = ConfigDict(from_attributes=True)
