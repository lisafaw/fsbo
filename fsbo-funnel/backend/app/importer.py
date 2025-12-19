import csv
import json
import os
from datetime import datetime
from typing import Dict, Iterable, List, Optional

import httpx
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from . import crud, schemas, zillow_scraper, zillow_config
from .db import SessionLocal

load_dotenv()

MLS_EXPIRED_URL = os.getenv("MLS_EXPIRED_URL", "")
ZILLOW_FSBO_URL = os.getenv("ZILLOW_FSBO_URL", "")
ZILLOW_ZIPCODES = [z.strip() for z in os.getenv("ZILLOW_ZIPCODES", "").split(",") if z.strip()]
FSBO_EXTRA_URLS = [u.strip() for u in os.getenv("FSBO_EXTRA_URLS", "").split(",") if u.strip()]


def _fetch_text(location: str) -> str:
    """Fetch text from a URL or local file path."""
    if not location:
        return ""
    if location.startswith("http://") or location.startswith("https://"):
        resp = httpx.get(location, timeout=30.0)
        resp.raise_for_status()
        return resp.text
    with open(location, "r", encoding="utf-8") as f:
        return f.read()


def _parse_records(text: str) -> List[Dict]:
    """Try JSON first, otherwise CSV."""
    if not text:
        return []
    text = text.strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return [parsed]
        if isinstance(parsed, list):
            return parsed
    except json.JSONDecodeError:
        pass

    reader = csv.DictReader(text.splitlines())
    return [row for row in reader]


def _to_lead(record: Dict, source: str, is_fsbo: bool = False, default_stage: str = "New") -> schemas.LeadCreate:
    def parse_dt(val: Optional[str]) -> Optional[datetime]:
        if not val:
            return None
        for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(val, fmt)
            except ValueError:
                continue
        return None

    return schemas.LeadCreate(
        address=record.get("address") or record.get("street") or "",
        city=record.get("city"),
        state=record.get("state"),
        zip_code=record.get("zip") or record.get("zip_code"),
        phone=record.get("phone"),
        email=record.get("email"),
        stage=record.get("stage", default_stage),
        source=source,
        listed_date=parse_dt(record.get("listed_date") or record.get("listed")),
        expired_date=parse_dt(record.get("expired_date") or record.get("expired")),
        notes=record.get("notes"),
        is_fsbo=is_fsbo,
    )


def import_from_location(db: Session, location: str, source: str, is_fsbo: bool = False, default_stage: str = "New") -> int:
    text = _fetch_text(location)
    records = _parse_records(text)
    leads = [_to_lead(rec, source=source, is_fsbo=is_fsbo, default_stage=default_stage) for rec in records if rec]
    crud.bulk_upsert(db, leads)
    return len(leads)


def run_imports(db: Optional[Session] = None) -> Dict[str, int]:
    """Pull data from configured sources and upsert leads."""
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True
    results: Dict[str, int] = {}
    if MLS_EXPIRED_URL:
        results["mls_expired"] = import_from_location(db, MLS_EXPIRED_URL, source="mls_expired", is_fsbo=False, default_stage="Expired")
    if ZILLOW_FSBO_URL:
        results["zillow_fsbo"] = import_from_location(db, ZILLOW_FSBO_URL, source="zillow_fsbo", is_fsbo=True)
    # Prefer explicit env var ZIPs, otherwise read persisted zillow zips
    zips_to_use = ZILLOW_ZIPCODES or zillow_config.read_zips()
    if zips_to_use:
        try:
            count = zillow_scraper.scrape_zillow_zips(db, zips_to_use, crud.upsert_lead)
        except Exception as exc:
            count = 0
            results["zillow_fsbo_zips_error"] = str(exc)
        results["zillow_fsbo_zips"] = count
    for idx, url in enumerate(FSBO_EXTRA_URLS):
        key = f"fsbo_extra_{idx+1}"
        results[key] = import_from_location(db, url, source=key, is_fsbo=True)
    if close_db:
        db.close()
    return results


def main():
    results = run_imports()
    for name, count in results.items():
        print(f"{name}: {count} leads imported")


if __name__ == "__main__":
    main()
