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


class PostcardTemplateBase(BaseModel):
    name: str
    headline: str = "Thinking of selling your home?"
    message: str = (
        "I help FSBO owners sell faster with pre-qualified buyers and a hands-on marketing plan."
    )
    offer: Optional[str] = "Free pricing review within 24 hours"
    call_to_action: Optional[str] = "Call or text me to see what your place could sell for this month."
    contact_name: Optional[str] = None
    contact_title: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    background_color: str = "#fef8ee"
    accent_color: str = "#2563eb"
    text_color: str = "#0f172a"


class PostcardTemplatePayload(PostcardTemplateBase):
    id: Optional[int] = None


class PostcardTemplate(PostcardTemplateBase):
    id: int
    created_at: datetime
    updated_at: datetime
    last_used_at: Optional[datetime] = None

    class Config:
        orm_mode = True
