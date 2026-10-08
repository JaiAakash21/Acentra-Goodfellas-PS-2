from datetime import datetime
from typing import Optional, Union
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
    created_at: Union[datetime, str]
    updated_at: Union[datetime, str]

    model_config = ConfigDict(from_attributes=True)
