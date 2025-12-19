import re
from typing import Optional

ABBREV = {
    "STREET": "ST",
    "ROAD": "RD",
    "AVENUE": "AVE",
    "DRIVE": "DR",
    "LANE": "LN",
    "COURT": "CT",
    "BOULEVARD": "BLVD",
}


def normalize_address(street: str, city: Optional[str] = None, state: Optional[str] = None, zip_code: Optional[str] = None) -> str:
    """Normalize address into a comparable uppercase string."""
    raw = " ".join([x for x in [street, city, state, zip_code] if x])
    s = raw.upper()
    s = re.sub(r"[.,#]", "", s)
    for k, v in ABBREV.items():
        s = re.sub(rf"\\b{k}\\b", v, s)
    return re.sub(r"\\s+", " ", s).strip()


def phone_digits(phone: Optional[str]) -> Optional[str]:
    if not phone:
        return None
    digits = re.sub(r"\\D", "", phone)
    return digits or None
