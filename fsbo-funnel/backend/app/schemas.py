from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class LeadBase(BaseModel):
    address: str
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    stage: Optional[str] = "New"
    source: str = "manual"
    listed_date: Optional[datetime] = None
    expired_date: Optional[datetime] = None
    notes: Optional[str] = None
    is_fsbo: bool = False


class LeadCreate(LeadBase):
    pass


class Lead(LeadBase):
    id: int
    normalized_address: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True
