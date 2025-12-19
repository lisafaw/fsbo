import json
from pathlib import Path

from backend.app import importer
from backend.app.schemas import LeadCreate


def test_parse_json_and_csv(tmp_path: Path):
    data = [{"address": "123 Main St", "city": "Austin", "state": "TX"}]
    json_path = tmp_path / "data.json"
    json_path.write_text(json.dumps(data))

    csv_path = tmp_path / "data.csv"
    csv_path.write_text("address,city,state\n1 North Rd,Dallas,TX\n")

    records_json = importer._parse_records(json_path.read_text())
    records_csv = importer._parse_records(csv_path.read_text())

    assert len(records_json) == 1
    assert records_json[0]["address"] == "123 Main St"
    assert len(records_csv) == 1
    assert records_csv[0]["city"] == "Dallas"


def test_to_lead_builds_schema():
    record = {
        "address": "55 Lake St",
        "city": "Denver",
        "state": "CO",
        "zip": "80203",
        "phone": "555-222-1111",
        "email": "a@b.com",
        "notes": "fsbo",
        "expired": "2024-01-02",
    }
    lead = importer._to_lead(record, source="mls_expired", is_fsbo=False)
    assert isinstance(lead, LeadCreate)
    assert lead.state == "CO"
    assert lead.zip_code == "80203"
    assert lead.expired_date.year == 2024
