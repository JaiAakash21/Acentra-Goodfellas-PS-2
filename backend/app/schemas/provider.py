from __future__ import annotations

from datetime import datetime
from typing import Optional, Union, List
from pydantic import BaseModel, ConfigDict, Field

DISCLAIMER = "Informational synthetic match only. Appointment availability and suitability are not guaranteed."


# Member 1 models
class Provider(BaseModel):
    model_config = ConfigDict(extra="ignore")

    provider_id: str
    name: str
    specialty: str
    keywords: list[str] = []
    languages: list[str] = ["en"]
    city: str | None = None
    synthetic: bool = True
    active: bool = True


class ProviderMatch(BaseModel):
    model_config = ConfigDict(extra="ignore")

    match_id: str
    case_id: str
    task_id: str
    provider_id: str
    match_reasons: list[str]
    score: float = Field(ge=0, le=1)
    disclaimer: str = DISCLAIMER


class ProviderMatchCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    task_id: str
    provider_id: str
    match_reasons: list[str] = Field(min_length=1, max_length=10)
    score: float = Field(ge=0, le=1)


# Member 4 models
class ProviderBase(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    specialty: str
    organization: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    zip_code: Optional[str] = None
    accepting_new_patients: bool = True
    in_network: bool = True
    rating: Optional[float] = None


class ProviderCreate(ProviderBase):
    pass


class ProviderRead(ProviderBase):
    id: str
    created_at: Union[datetime, str]
    updated_at: Union[datetime, str]

    model_config = ConfigDict(from_attributes=True, extra="ignore")
