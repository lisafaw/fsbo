from typing import Iterable, List, Optional
from sqlalchemy.orm import Session
from . import models, schemas, utils


def upsert_lead(db: Session, lead_in: schemas.LeadCreate) -> models.Lead:
    normalized = utils.normalize_address(lead_in.address, lead_in.city, lead_in.state, lead_in.zip_code)
    lead = (
        db.query(models.Lead)
        .filter(models.Lead.normalized_address == normalized)
        .one_or_none()
    )
    if lead:
        for field, value in lead_in.dict().items():
            setattr(lead, field, value)
        lead.normalized_address = normalized
    else:
        lead = models.Lead(**lead_in.dict(), normalized_address=normalized)
        db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


def bulk_upsert(db: Session, leads: Iterable[schemas.LeadCreate]) -> List[models.Lead]:
    saved = []
    for lead_in in leads:
        saved.append(upsert_lead(db, lead_in))
    return saved


def list_leads(db: Session, source: Optional[str] = None) -> List[models.Lead]:
    q = db.query(models.Lead).order_by(models.Lead.created_at.desc())
    if source:
        q = q.filter(models.Lead.source == source)
    return q.all()
