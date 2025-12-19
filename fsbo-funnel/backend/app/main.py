import os
import re
from fastapi import FastAPI, Depends, Request, Form
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from .db import Base, engine, get_db
from . import crud, schemas, importer, zillow_config
from fastapi import HTTPException
from pydantic import BaseModel
from typing import List

load_dotenv()

Base.metadata.create_all(bind=engine)

app = FastAPI(title="FSBO Funnel")
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
def home(request: Request, db: Session = Depends(get_db)):
    leads = crud.list_leads(db)
    return templates.TemplateResponse("index.html", {"request": request, "leads": leads})


@app.post("/leads")
def add_lead(
    address: str = Form(...),
    city: str = Form(""),
    state: str = Form(""),
    zip_code: str = Form(""),
    phone: str = Form(""),
    email: str = Form(""),
    notes: str = Form(""),
    source: str = Form("manual"),
    db: Session = Depends(get_db),
):
    lead_in = schemas.LeadCreate(
        address=address,
        city=city or None,
        state=state or None,
        zip_code=zip_code or None,
        phone=phone or None,
        email=email or None,
        notes=notes or None,
        source=source,
        is_fsbo=source.startswith("fsbo") or "fsbo" in source,
    )
    crud.upsert_lead(db, lead_in)
    return RedirectResponse("/", status_code=302)


@app.post("/import")
def trigger_import(db: Session = Depends(get_db)):
    results = importer.run_imports(db)
    return results


class ZipPayload(BaseModel):
    zipcodes: List[str]


@app.get("/zillow-searches")
def get_zillow_searches():
    zips = zillow_config.read_zips()
    return {"zipcodes": zips}


@app.post("/zillow-searches")
def post_zillow_searches(payload: ZipPayload):
    # Expect a JSON array of zip strings
    raw_list = payload.zipcodes or []
    parts = [p.strip() for p in raw_list if p and p.strip()]
    invalid = [p for p in parts if not re.fullmatch(r"\d{5}(?:-\d{4})?", p)]
    if invalid:
        raise HTTPException(status_code=400, detail={"invalid": invalid})
    try:
        zillow_config.write_zips(parts)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"saved": len(parts)}


@app.delete("/zillow-searches/{zip_code}")
def delete_zillow_search(zip_code: str):
    if not re.fullmatch(r"\d{5}(?:-\d{4})?", zip_code):
        raise HTTPException(status_code=400, detail={"invalid": [zip_code]})
    removed = zillow_config.remove_zip(zip_code)
    if not removed:
        raise HTTPException(status_code=404, detail={"not_found": zip_code})
    return {"removed": zip_code}


@app.get("/api/leads")
def api_leads(db: Session = Depends(get_db)):
    return crud.list_leads(db)


@app.get("/postcards")
def postcard_page(request: Request, db: Session = Depends(get_db)):
    saved_templates = crud.list_postcard_templates(db)
    return templates.TemplateResponse(
        "postcards.html", {"request": request, "templates": saved_templates}
    )


@app.get("/api/postcards", response_model=List[schemas.PostcardTemplate])
def api_postcards(db: Session = Depends(get_db)):
    return crud.list_postcard_templates(db)


@app.get("/api/postcards/{template_id}", response_model=schemas.PostcardTemplate)
def api_postcard(template_id: int, db: Session = Depends(get_db)):
    template = crud.get_postcard_template(db, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@app.post("/api/postcards", response_model=schemas.PostcardTemplate)
def save_postcard(template: schemas.PostcardTemplatePayload, db: Session = Depends(get_db)):
    saved = crud.upsert_postcard_template(db, template)
    return saved
