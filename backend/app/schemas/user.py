from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Role


class User(BaseModel):
    user_id: str
    firebase_uid: str | None = None
    name: str
    email: str
    role: Role
    case_ids: list[str] = []
    language: str = "en"
    active: bool = True


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str | None = Field(None, pattern=r"^[A-Za-z0-9_-]{3,40}$")
    firebase_uid: str | None = Field(None, max_length=128)
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    role: Role
    language: str = Field("en", pattern=r"^[a-z]{2}(-[A-Za-z]{2})?$")
