import json
import os
import re
from typing import Dict, List, Optional

import httpx
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}


def _cookie_dict() -> Dict[str, str]:
    """Parse optional ZILLOW_COOKIE env as semicolon-separated cookie header."""
    raw = os.getenv("ZILLOW_COOKIE", "")
    cookies: Dict[str, str] = {}
    for part in [p.strip() for p in raw.split(";") if p.strip()]:
        if "=" in part:
            k, v = part.split("=", 1)
            cookies[k.strip()] = v.strip()
    return cookies


def _client() -> httpx.Client:
    return httpx.Client(
        headers=HEADERS,
        cookies=_cookie_dict(),
        timeout=30.0,
        follow_redirects=True,
        http2=True,
    )


def _extract_json_from_html(html: str) -> Optional[dict]:
    """Try to locate embedded JSON blobs in Zillow pages and return the first parsed object."""
    soup = BeautifulSoup(html, "html.parser")

    # Preferred: the __NEXT_DATA__ script tag contains the full search state
    next_data = soup.find("script", id="__NEXT_DATA__")
    if next_data and next_data.string:
        try:
            return json.loads(next_data.string)
        except Exception:
            pass

    # Fallback: inspect other script tags for JSON-like content
    for script in soup.find_all("script"):
        text = script.string or script.get_text("", strip=True)
        if not text:
            continue
        if "searchResults" in text or "cat1" in text:
            m = re.search(r"(\{.*\})", text, flags=re.DOTALL)
            if not m:
                continue
            try:
                data = json.loads(m.group(1))
                return data
            except Exception:
                continue
    return None


def _find_key(obj: dict, key: str):
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            res = _find_key(v, key)
            if res is not None:
                return res
    elif isinstance(obj, list):
        for item in obj:
            res = _find_key(item, key)
            if res is not None:
                return res
    return None


def _extract_listings(data: dict) -> List[Dict]:
    """Try several known paths to get listResults."""
    candidates = [
        ["props", "pageProps", "searchPageState", "cat1", "searchResults", "listResults"],
        ["searchPageState", "cat1", "searchResults", "listResults"],
        ["cat1", "searchResults", "listResults"],
    ]
    for path in candidates:
        node = data
        ok = True
        for key in path:
            if isinstance(node, dict) and key in node:
                node = node[key]
            else:
                ok = False
                break
        if ok and isinstance(node, list):
            return node

    found = _find_key(data, "listResults")
    if isinstance(found, list):
        return found
    return []


def _call_search_endpoint(zip_code: str) -> Optional[dict]:
    """Call Zillow's JSON search endpoint to avoid HTML scraping."""
    search_state = {
        "pagination": {},
        "usersSearchTerm": zip_code,
        "mapBounds": None,
        "isMapVisible": True,
        "filterState": {
            "isForSaleByOwner": {"value": True},
            "isAllHomes": {"value": True},
        },
        "isListVisible": True,
    }
    wants = {"cat1": ["listResults", "mapResults"], "cat2": ["total"]}
    params = {
        "searchQueryState": json.dumps(search_state),
        "wants": json.dumps(wants),
        "requestId": "2",
    }
    try:
        with _client() as client:
            resp = client.get(
                "https://www.zillow.com/search/GetSearchPageState.htm",
                params=params,
            )
        if resp.status_code == 403:
            raise RuntimeError("Zillow returned 403 (likely bot protection). Try setting ZILLOW_COOKIE from a logged-in browser session or supply a CSV/JSON feed instead.")
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        # Bubble up runtime errors; return None for other parse issues
        if isinstance(exc, RuntimeError):
            raise
        return None


def scrape_zillow_for_zip(zip_code: str) -> List[Dict]:
    """Scrape Zillow for FSBO listings in a zipcode. Returns list of simple record dicts.

    This is a best-effort extractor that tries to find Zillow's embedded JSON "listResults".
    Zillow pages are subject to change; expect occasional failures and adjust the extractor.
    """
    # First try the JSON search endpoint
    data = _call_search_endpoint(zip_code)
    listings = _extract_listings(data) if data else []

    # Fallback: request HTML and parse embedded JSON
    if not listings:
        url = f"https://www.zillow.com/homes/{zip_code}/fsbo/"
        try:
            with _client() as client:
                resp = client.get(url)
            if resp.status_code == 403:
                raise RuntimeError("Zillow returned 403 (bot protection) while fetching HTML. Use ZILLOW_COOKIE or provide a CSV/JSON feed.")
            resp.raise_for_status()
        except Exception as exc:
            if isinstance(exc, RuntimeError):
                raise
            return []

        data = _extract_json_from_html(resp.text)
        listings = _extract_listings(data) if data else []

    if not listings:
        return []

    records: List[Dict] = []
    for item in listings:
        try:
            # Zillow listing structures vary; we attempt to extract the common fields
            h = item.get("hdpData", {}) or item
            home = h.get("homeInfo") if isinstance(h, dict) else None
            address = item.get("address") or (home.get("streetAddress") if home else None) or item.get("streetAddress")
            city = item.get("city") or (home.get("city") if home else None)
            state = item.get("state") or (home.get("state") if home else None)
            zipcode = item.get("zipcode") or (home.get("zipCode") if home else None) or zip_code
            detail = item.get("detailUrl") or item.get("detail_url") or item.get("detailUrl")

            rec = {
                "address": address or "",
                "city": city,
                "state": state,
                "zip": zipcode,
                "phone": None,
                "email": None,
                "notes": detail,
            }
            records.append(rec)
        except Exception:
            continue

    return records


def scrape_zillow_zips(db, zip_codes: List[str], upsert_fn) -> int:
    """Scrape multiple zips and call `upsert_fn(db, lead_in)` for each LeadCreate-like object.

    `upsert_fn` should accept `(db, lead_in: schemas.LeadCreate)` and will be supplied by importer.
    Returns number of leads processed.
    """
    from . import schemas

    total = 0
    for z in zip_codes:
        recs = scrape_zillow_for_zip(z.strip())
        for r in recs:
            lead = schemas.LeadCreate(
                address=r.get("address") or "",
                city=r.get("city"),
                state=r.get("state"),
                zip_code=r.get("zip"),
                phone=r.get("phone"),
                email=r.get("email"),
                notes=r.get("notes"),
                source=f"zillow_fsbo:{z}",
                is_fsbo=True,
            )
            upsert_fn(db, lead)
            total += 1
    return total
