from datetime import datetime
from typing import Optional, List, Union
from enum import Enum
from pydantic import BaseModel, ConfigDict


class CaseStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    REVIEW_REQUIRED = "review_required"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CaseBase(BaseModel):
    patient_id: str
    synthetic_mrn: str
    primary_diagnosis: Optional[str] = None
    summary: Optional[str] = None
    assigned_coordinator_id: Optional[str] = None
    discharge_date: Optional[str] = None


class CaseCreate(CaseBase):
    pass


class CaseUpdate(BaseModel):
    status: Optional[CaseStatus] = None
    primary_diagnosis: Optional[str] = None
    summary: Optional[str] = None
    assigned_coordinator_id: Optional[str] = None
    discharge_date: Optional[str] = None


class CaseRead(CaseBase):
    id: str
    status: CaseStatus
    created_at: Union[datetime, str]
    updated_at: Union[datetime, str]

    model_config = ConfigDict(from_attributes=True)
