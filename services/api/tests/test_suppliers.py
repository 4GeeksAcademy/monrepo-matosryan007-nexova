import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import main as api  # noqa: E402
from conftest import sign_in  # noqa: E402
from seed import SUPPLIERS_SEED, main as seed_main  # noqa: E402

BASE = "/api/suppliers"
NEW = {
    "name": "Test Co", "country": "Spain", "categories": ["job_boards"],
    "monthly_rate": 100.0, "currency": "EUR", "status": "active",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPPLIERS_DB_PATH", str(tmp_path / "suppliers.json"))
    with TestClient(api.app) as c:  # context manager runs startup (open + seed)
        yield sign_in(c)


def test_seeded_on_startup_with_all_briefing_suppliers(client):
    rows = client.get(BASE).json()
    assert len(rows) == len(SUPPLIERS_SEED) == 15
    assert {r["name"] for r in rows} == {s["name"] for s in SUPPLIERS_SEED}
    assert all(r["updated_at"] for r in rows)


def test_seed_is_idempotent_and_keeps_edits(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPPLIERS_DB_PATH", str(tmp_path / "s.json"))
    with TestClient(api.app) as c:
        sign_in(c)
        c.patch(f"{BASE}/1/rate", json={"monthly_rate": 9999})
    with TestClient(api.app) as c:  # restart: data persisted, not re-seeded
        sign_in(c)
        rows = c.get(BASE).json()
        assert len(rows) == 15
        assert c.get(f"{BASE}/1").json()["monthly_rate"] == 9999


def test_filter_by_country(client):
    rows = client.get(f"{BASE}/country/USA").json()
    assert rows and all(r["country"] == "USA" for r in rows)
    assert len(rows) == 7
    assert client.get(f"{BASE}/country/France").status_code == 422


def test_filter_by_category_and_status(client):
    ats = client.get(f"{BASE}/category/ats_software").json()
    assert {r["name"] for r in ats} == {"Workable", "Greenhouse"}
    active = client.get(f"{BASE}/category/ats_software", params={"status": "active"}).json()
    assert [r["name"] for r in active] == ["Workable"]
    assert client.get(f"{BASE}/category/catering").status_code == 422


def test_create_supplier(client):
    res = client.post(BASE, json=NEW)
    assert res.status_code == 201
    body = res.json()
    assert body["id"] == 16 and body["updated_at"]
    assert client.get(f"{BASE}/{body['id']}").json()["name"] == "Test Co"


@pytest.mark.parametrize("change", [
    {"country": None},                     # no country
    {"country": "France"},                 # not Spain/USA
    {"status": "pending"},                 # not active/suspended
    {"status": None},
    {"currency": "USD"},                   # Spain must be EUR
    {"country": "USA"},                    # USA with EUR
    {"monthly_rate": 0},
    {"monthly_rate": -5},
    {"categories": []},
    {"categories": ["catering"]},
    {"name": ""},
    {"contract_renewal_date": "31/03/2025"},
    {"contact_email": "not-an-email"},
    {"updated_at": "2020-01-01T00:00:00"},  # system-generated, not accepted
])
def test_invalid_input_rejected_with_422_and_not_stored(client, change):
    body = {**NEW, **change}
    body = {k: v for k, v in body.items() if v is not None}
    assert client.post(BASE, json=body).status_code == 422
    assert len(client.get(BASE).json()) == 15


def test_rate_update_records_timestamp(client):
    before = client.get(f"{BASE}/4").json()
    after = client.patch(f"{BASE}/4/rate", json={"monthly_rate": 350.5}).json()
    assert after["monthly_rate"] == 350.5
    assert after["updated_at"] > before["updated_at"]
    assert client.get(f"{BASE}/4").json()["updated_at"] == after["updated_at"]


@pytest.mark.parametrize("bad", [0, -1, "abc"])
def test_bad_rate_rejected(client, bad):
    before = client.get(f"{BASE}/4").json()
    assert client.patch(f"{BASE}/4/rate", json={"monthly_rate": bad}).status_code == 422
    assert client.get(f"{BASE}/4").json() == before


def test_status_change_keeps_supplier_and_rate_timestamp(client):
    before = client.get(f"{BASE}/1").json()
    res = client.patch(f"{BASE}/1/status", json={"status": "suspended"}).json()
    assert res["status"] == "suspended" and res["updated_at"] == before["updated_at"]
    assert client.patch(f"{BASE}/1/status", json={"status": "deleted"}).status_code == 422
    assert len(client.get(BASE).json()) == 15  # suspended, never deleted


def test_not_found(client):
    assert client.get(f"{BASE}/999").status_code == 404
    assert client.patch(f"{BASE}/999/rate", json={"monthly_rate": 1}).status_code == 404
    assert client.patch(f"{BASE}/999/status", json={"status": "active"}).status_code == 404


def test_list_filters_by_country_and_category_query_params(client):
    assert len(client.get(BASE, params={"country": "USA"}).json()) == 7
    ats = client.get(BASE, params={"category": "ats_software"}).json()
    assert {r["name"] for r in ats} == {"Workable", "Greenhouse"}
    both = client.get(BASE, params={"country": "USA", "category": "ats_software"}).json()
    assert [r["name"] for r in both] == ["Greenhouse"]
    assert client.get(BASE, params={"country": "France"}).status_code == 422
    assert client.get(BASE, params={"category": "catering"}).status_code == 422


def test_spec_paths_without_api_prefix_work_too(client):
    assert len(client.get("/suppliers").json()) == 15
    assert client.get("/suppliers/1").status_code == 200
    assert client.get("/suppliers", params={"country": "Spain"}).status_code == 200
    assert client.post("/suppliers", json=NEW).status_code == 201
    assert client.post("/suppliers", json={**NEW, "status": "pending"}).status_code == 422
    assert client.patch("/suppliers/1/rate", json={"monthly_rate": 5}).status_code == 200
    assert client.patch("/suppliers/1/status", json={"status": "suspended"}).status_code == 200
    assert client.delete("/suppliers/16").status_code == 200


def test_delete_supplier(client):
    res = client.delete(f"{BASE}/3")
    assert res.status_code == 200 and res.json()["id"] == 3  # returns the removed supplier
    assert client.get(f"{BASE}/3").status_code == 404
    assert len(client.get(BASE).json()) == 14
    assert client.delete(f"{BASE}/3").status_code == 404
    assert client.delete(f"{BASE}/999").status_code == 404


def test_seed_command_reports_count_and_creates_no_duplicates(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SUPPLIERS_DB_PATH", str(tmp_path / "seed.json"))
    seed_main()
    assert "Seeded 15 suppliers" in capsys.readouterr().out
    seed_main()  # second run: database already has data
    out = capsys.readouterr().out
    assert "Inserted 0 suppliers" in out and "already has 15" in out
