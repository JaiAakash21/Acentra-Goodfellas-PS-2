from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ProviderBase(BaseModel):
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
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
