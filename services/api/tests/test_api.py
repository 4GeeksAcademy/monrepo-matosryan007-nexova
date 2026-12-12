import csv
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import main as api  # noqa: E402
from conftest import sign_in  # noqa: E402

CSV_PATH = ROOT.parent.parent / "services" / "data-analysis-utility" / "incidents.csv"
client: TestClient  # set per test by the fixture below
ANALYZE = "/api/incidents/analyze"
EXPORT = "/api/incidents/results/export"
needs_csv = pytest.mark.skipif(not CSV_PATH.exists(), reason="incidents.csv test data not present")


@pytest.fixture(autouse=True)
def _signed_in_client():
    global client
    with TestClient(api.app) as c:  # the context manager runs startup, which opens the databases
        client = sign_in(c)
        yield


def upload(data: bytes, name: str = "incidents.csv"):
    return client.post(ANALYZE, files={"file": (name, data, "text/csv")})


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


@needs_csv
def test_analyze_returns_briefing_numbers():
    res = upload(CSV_PATH.read_bytes())
    assert res.status_code == 200
    body = res.json()
    assert (body["total_records"], body["valid_records"], body["invalid_records"]) == (100, 96, 4)
    assert body["by_category"]["TECHNICAL"] == 28
    assert body["by_status"] == {"OPEN": 27, "CLOSED": 56, "DISCARDED": 13}
    assert body["score_counts"] == {"1": 2, "2": 5, "3": 10, "4": 22, "5": 17}
    assert round(body["average_score"], 2) == 3.84
    assert body["source_file"] == "incidents.csv"


@needs_csv
def test_responses_never_contain_emails():
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as fh:
        emails = {r["customer_email"] for r in csv.DictReader(fh) if r["customer_email"]}
    analysed = upload(CSV_PATH.read_bytes())
    exported = client.post(EXPORT, json=analysed.json())
    for text in (analysed.text, exported.text):
        assert "@" not in text
        assert not [e for e in emails if e in text]


@needs_csv
def test_get_export_returns_last_analysis():
    api._last_results.clear()
    assert client.get(EXPORT).status_code == 404
    upload(CSV_PATH.read_bytes())
    res = client.get(EXPORT)
    assert res.status_code == 200 and "attachment" in res.headers["content-disposition"]
    assert "Summary,Valid records,96," in res.text.splitlines()
    assert "@" not in res.text


@needs_csv
def test_export_round_trip():
    exported = client.post(EXPORT, json=upload(CSV_PATH.read_bytes()).json())
    assert exported.status_code == 200
    assert exported.headers["content-type"].startswith("text/csv")
    assert "attachment" in exported.headers["content-disposition"]
    lines = exported.text.splitlines()
    assert lines[0] == "section,metric,value,percent_of_valid"
    assert "Summary,Valid records,96," in lines


def test_bad_uploads_give_422_without_echoing_content():
    secret = "leak.me@example.com"
    res = upload(f"foo,bar\n{secret},1\n".encode())
    assert res.status_code == 422 and secret not in res.text
    assert upload(b"").status_code == 422
    assert upload(b"\xff\xfe\x00bad").status_code == 422


def test_oversized_upload_is_rejected(monkeypatch):
    monkeypatch.setattr(api, "MAX_UPLOAD_BYTES", 100)
    assert upload(b"x" * 500).status_code == 413
