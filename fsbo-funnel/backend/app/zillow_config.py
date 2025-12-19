import os
from typing import List

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "data")
ZIPS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "data", "zillow_zips.txt")


def _ensure_data_dir():
    d = os.path.dirname(ZIPS_FILE)
    os.makedirs(d, exist_ok=True)


def read_zips() -> List[str]:
    _ensure_data_dir()
    try:
        with open(ZIPS_FILE, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        return []


def write_zips(zips: List[str]) -> None:
    _ensure_data_dir()
    with open(ZIPS_FILE, "w", encoding="utf-8") as f:
        for z in zips:
            f.write(z.strip() + "\n")


def remove_zip(zip_code: str) -> bool:
    """Remove a zip from the stored list. Returns True if removed, False if not found."""
    zips = read_zips()
    if zip_code in zips:
        zips = [z for z in zips if z != zip_code]
        write_zips(zips)
        return True
    return False
