from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, UniqueConstraint
from .db import Base


class Lead(Base):
    __tablename__ = "leads"
    id = Column(Integer, primary_key=True)
    address = Column(String, nullable=False)
    city = Column(String)
    state = Column(String)
    zip_code = Column(String)
    normalized_address = Column(String, unique=True, index=True)
    phone = Column(String)
    email = Column(String)
    stage = Column(String, default="New")
    source = Column(String, nullable=False)
    listed_date = Column(DateTime)
    expired_date = Column(DateTime)
    notes = Column(String)
    is_fsbo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("normalized_address", name="uq_normalized_address"),
    )
