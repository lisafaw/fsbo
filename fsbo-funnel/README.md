# FSBO Funnel

FastAPI tool to ingest daily expired MLS listings and FSBO sources (Zillow or other feeds), normalize/merge them, and present a marketing-ready lead list.

## Setup
1. Create a virtual env and install deps:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in source URLs/paths. You can point URLs to HTTP endpoints or local files (CSV or JSON).
   - `MLS_EXPIRED_URL` — expired listings feed
   - `ZILLOW_FSBO_URL` — Zillow FSBO feed
   - `FSBO_EXTRA_URLS` — comma-separated additional FSBO feeds
3. Start the app:
   ```bash
   make dev 
   ```
   Visit http://localhost:8000 to view/import leads.

## Importing
- Run imports manually:
  ```bash
  make import
  ```
- Or trigger from the UI via **Run Imports**.
- Feeds can be CSV or JSON. Expected columns/keys: `address`, `city`, `state`, `zip`/`zip_code`, `phone`, `email`, `notes`, `listed_date`, `expired_date`. Extra columns are ignored.
- Example CSV: `data/sample_expired.csv`.
- Zillow FSBO scraping:
  - Add ZIP codes via the UI (Setup Zillow Searches) or set `ZILLOW_ZIPCODES=47711,12345` in `.env`.
  - Zillow uses bot protection. If imports return 403/0 leads, supply a session cookie string from your logged-in browser as `ZILLOW_COOKIE="key=value; key2=value2"` in `.env`, or export the search results to CSV/JSON and set `ZILLOW_FSBO_URL` to that file instead.

## Tests
```bash
make test
```
