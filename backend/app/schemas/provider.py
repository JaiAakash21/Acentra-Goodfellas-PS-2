from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

DISCLAIMER = "Informational synthetic match only. Appointment availability and suitability are not guaranteed."


class Provider(BaseModel):
    provider_id: str
    name: str
    specialty: str
    keywords: list[str] = []
    languages: list[str] = ["en"]
    city: str | None = None
    synthetic: bool = True
    active: bool = True


class ProviderMatch(BaseModel):
    match_id: str
    case_id: str
    task_id: str
    provider_id: str
    match_reasons: list[str]
    score: float = Field(ge=0, le=1)
    disclaimer: str = DISCLAIMER


class ProviderMatchCreate(BaseModel):
    """Body Member 4's matcher can POST. Task/provider existence is verified server-side."""
    model_config = ConfigDict(extra="forbid")

    task_id: str
    provider_id: str
    match_reasons: list[str] = Field(min_length=1, max_length=10)
    score: float = Field(ge=0, le=1)
