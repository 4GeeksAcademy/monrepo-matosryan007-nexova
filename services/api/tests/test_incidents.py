import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent.parent / "scripts"))

import shared_path  # noqa: E402,F401
import auth  # noqa: E402
import incident_seed  # noqa: E402
import main as api  # noqa: E402
import seed_incidents  # noqa: E402
from incident_store import IncidentStore  # noqa: E402
from conftest import sign_in  # noqa: E402

CSV_PATH = ROOT.parent / "data-analysis-utility" / "incidents.csv"
needs_csv = pytest.mark.skipif(not CSV_PATH.exists(), reason="incidents.csv test data not present")
BASE = "/api/incidents"
NEW = {
    "title": "ATS will not load", "description": "The ATS times out for the Valencia team.",
    "category": "technical_failure", "origin": "internal", "branch": "valencia_operations",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPPLIERS_DB_PATH", str(tmp_path / "suppliers.json"))
    monkeypatch.setenv("AUTH_DB_PATH", str(tmp_path / "auth.json"))
    monkeypatch.setattr(auth, "SECRET_KEY", "test-secret")
    with TestClient(api.app, raise_server_exceptions=False) as c:
        assert c.post("/users", json={"email": "agent@example.com", "password": "password-123"}).status_code == 201
        token = c.post("/auth/login", data={"username": "agent@example.com", "password": "password-123"}).json()["access_token"]
        c.headers["Authorization"] = f"Bearer {token}"
        yield c


def create(client, **over):
    res = client.post(BASE, json={**NEW, **over})
    assert res.status_code == 201, res.text
    return res.json()


def field_errors(res):
    return {e["field"]: e["message"] for e in res.json()["errors"]}


# ---- create ----
def test_create_generates_id_timestamps_and_defaults_to_open(client):
    inc = create(client)
    assert inc["id"] and inc["status"] == "open"
    assert inc["created_at"] == inc["updated_at"]
    assert (inc["origin"], inc["branch"], inc["category"]) == ("internal", "valencia_operations", "technical_failure")


def test_create_requires_auth(client):
    client.headers.pop("Authorization")
    assert client.post(BASE, json=NEW).status_code == 401
    assert client.get(BASE).status_code == 401


@pytest.mark.parametrize("missing", ["title", "description", "category", "origin", "branch"])
def test_missing_required_field_is_400_naming_the_field(client, missing):
    body = {k: v for k, v in NEW.items() if k != missing}
    res = client.post(BASE, json=body)
    assert res.status_code == 400
    assert field_errors(res)[missing].endswith("is required.")


def test_blank_title_and_description_are_400(client):
    res = client.post(BASE, json={**NEW, "title": "   ", "description": ""})
    assert res.status_code == 400
    assert set(field_errors(res)) == {"title", "description"}
    assert "cannot be empty" in field_errors(res)["title"]


@pytest.mark.parametrize("field,value", [
    ("category", "billing"), ("origin", "supplier"), ("branch", "madrid"), ("status", "resolved"),
])
def test_values_outside_the_briefing_are_400_with_allowed_values(client, field, value):
    res = client.post(BASE, json={**NEW, field: value})
    assert res.status_code == 400
    assert "Allowed values" in field_errors(res)[field]


def test_system_fields_cannot_be_sent(client):
    res = client.post(BASE, json={**NEW, "created_at": "2020-01-01T00:00:00Z", "id": 9})
    assert res.status_code == 400
    assert set(field_errors(res)) == {"created_at", "id"}


def test_every_briefing_branch_origin_and_category_is_accepted(client):
    for branch in ("central", "valencia_operations", "miami_office", "remote"):
        create(client, branch=branch)
    for origin in ("customer", "branch", "internal"):
        create(client, origin=origin)
    for cat in ("technical_failure", "process_error", "client_complaint", "candidate_issue",
                "staff_issue", "sla_breach", "data_quality", "other"):
        create(client, category=cat)
    assert create(client, status="in_progress")["status"] == "in_progress"


def test_malformed_json_is_400_not_a_stack_trace(client):
    res = client.post(BASE, content="{not json", headers={"Content-Type": "application/json"})
    assert res.status_code == 400 and "Traceback" not in res.text


# ---- read ----
def test_read_endpoints_work_on_an_empty_database(client):
    assert client.get(BASE).json() == []
    s = client.get(f"{BASE}/summary").json()
    assert s["total"] == 0
    assert set(s["by_status"]) == {"open", "in_progress", "resolved", "discarded"}
    assert all(v == 0 for k in ("by_status", "by_category", "by_origin", "by_branch") for v in s[k].values())
    assert set(s["by_branch"]) == {"central", "valencia_operations", "miami_office", "remote"}


def test_get_by_id_and_404(client):
    inc = create(client)
    assert client.get(f"{BASE}/{inc['id']}").json() == inc
    res = client.get(f"{BASE}/9999")
    assert res.status_code == 404 and res.json()["detail"] == "Incident not found."


def test_list_filters_are_combinable_and_validated(client):
    create(client, origin="branch", branch="miami_office", category="sla_breach")
    create(client, origin="customer", branch="central", category="client_complaint")
    create(client, origin="branch", branch="remote")
    assert len(client.get(BASE).json()) == 3
    assert len(client.get(BASE, params={"origin": "branch"}).json()) == 2
    assert len(client.get(BASE, params={"origin": "branch", "branch": "miami_office"}).json()) == 1
    assert [i["category"] for i in client.get(BASE, params={"category": "sla_breach"}).json()] == ["sla_breach"]
    assert client.get(BASE, params={"status": "in_progress"}).json() == []
    res = client.get(BASE, params={"branch": "madrid"})
    assert res.status_code == 400 and "branch" in field_errors(res)


def test_list_is_newest_first(client):
    a, b = create(client, title="first"), create(client, title="second")
    assert [i["id"] for i in client.get(BASE).json()] == [b["id"], a["id"]]


def test_summary_counts_by_status_category_origin_branch(client):
    create(client, origin="customer", branch="central", category="sla_breach")
    inc = create(client, origin="branch", branch="miami_office", category="sla_breach")
    client.patch(f"{BASE}/{inc['id']}/status", json={"status": "in_progress"})
    s = client.get(f"{BASE}/summary").json()
    assert s["total"] == 2
    assert (s["by_status"]["open"], s["by_status"]["in_progress"]) == (1, 1)
    assert s["by_category"]["sla_breach"] == 2
    assert (s["by_origin"]["customer"], s["by_origin"]["branch"], s["by_origin"]["internal"]) == (1, 1, 0)
    assert (s["by_branch"]["central"], s["by_branch"]["miami_office"]) == (1, 1)


# ---- lifecycle ----
@pytest.mark.parametrize("path", [
    ["in_progress", "resolved"], ["in_progress", "discarded"], ["discarded"],
])
def test_valid_transitions(client, path):
    inc = create(client)
    for step in path:
        res = client.patch(f"{BASE}/{inc['id']}/status", json={"status": step})
        assert res.status_code == 200 and res.json()["status"] == step


def test_transition_updates_updated_at_but_not_created_at(client):
    inc = create(client)
    out = client.patch(f"{BASE}/{inc['id']}/status", json={"status": "in_progress"}).json()
    assert out["created_at"] == inc["created_at"] and out["updated_at"] > inc["updated_at"]


@pytest.mark.parametrize("start,target", [
    ("open", "resolved"), ("open", "open"), ("in_progress", "open"), ("in_progress", "in_progress"),
])
def test_invalid_transitions_are_400_and_change_nothing(client, start, target):
    inc = create(client)
    if start == "in_progress":
        client.patch(f"{BASE}/{inc['id']}/status", json={"status": "in_progress"})
    res = client.patch(f"{BASE}/{inc['id']}/status", json={"status": target})
    assert res.status_code == 400 and "status" in field_errors(res)
    assert client.get(f"{BASE}/{inc['id']}").json()["status"] == start


@pytest.mark.parametrize("final", ["resolved", "discarded"])
def test_final_states_cannot_change(client, final):
    inc = create(client)
    if final == "resolved":
        client.patch(f"{BASE}/{inc['id']}/status", json={"status": "in_progress"})
    client.patch(f"{BASE}/{inc['id']}/status", json={"status": final})
    for target in ("open", "in_progress", "resolved", "discarded"):
        res = client.patch(f"{BASE}/{inc['id']}/status", json={"status": target})
        assert res.status_code == 400 and "final state" in field_errors(res)["status"]


def test_patch_rejects_unknown_status_other_fields_and_missing_incident(client):
    inc = create(client)
    assert client.patch(f"{BASE}/{inc['id']}/status", json={"status": "closed"}).status_code == 400
    assert client.patch(f"{BASE}/{inc['id']}/status", json={}).status_code == 400
    res = client.patch(f"{BASE}/{inc['id']}/status", json={"status": "in_progress", "title": "hijack"})
    assert res.status_code == 400
    assert client.get(f"{BASE}/{inc['id']}").json()["title"] == NEW["title"]
    assert client.patch(f"{BASE}/9999/status", json={"status": "in_progress"}).status_code == 404


# ---- error handling ----
def test_unhandled_exception_is_a_generic_500_without_details(client, monkeypatch):
    def boom(self):
        raise RuntimeError("secret internal detail /etc/passwd")
    monkeypatch.setattr(IncidentStore, "summary", boom)
    res = client.get(f"{BASE}/summary")
    assert res.status_code == 500
    assert res.json() == {"message": "Something went wrong on our side. Please try again later."}
    assert "secret" not in res.text and "Traceback" not in res.text


def test_other_routes_keep_the_default_422(client):
    assert client.get("/api/suppliers/country/France").status_code == 422
    res = client.post(f"{BASE}/analyze", files={"file": ("x.csv", b"", "text/csv")})
    assert res.status_code == 422  # the CSV analyzer keeps its own contract


# ---- historical seed ----
@needs_csv
def test_summary_endpoint_after_seeding_matches_the_briefing(client):
    report = incident_seed.seed_file(CSV_PATH, client.app.state.incident_store)
    assert report.inserted == 96
    s = client.get(f"{BASE}/summary").json()
    assert s["total"] == 96
    assert {k: v for k, v in s["by_status"].items() if v} == {"open": 27, "resolved": 56, "discarded": 13}
    assert {k: v for k, v in s["by_category"].items() if v} == {
        "technical_failure": 49, "process_error": 35, "client_complaint": 12}
    assert s["by_origin"]["customer"] == 96 and s["by_branch"]["central"] == 96



@needs_csv
def test_seed_matches_the_briefing_expected_values(tmp_path):
    store = IncidentStore.in_memory()
    report = incident_seed.seed_file(CSV_PATH, store)
    assert (report.total, report.inserted, report.already_loaded, len(report.rejected)) == (100, 96, 0, 4)
    s = store.summary()
    assert s.total == 96
    assert {k: v for k, v in s.by_status.items() if v} == {"open": 27, "resolved": 56, "discarded": 13}
    assert {k: v for k, v in s.by_category.items() if v} == {
        "technical_failure": 49, "process_error": 35, "client_complaint": 12}
    assert s.by_origin == {"customer": 96, "branch": 0, "internal": 0}
    assert s.by_branch["central"] == 96
    store.close()


@needs_csv
def test_seed_transforms_fields_as_the_briefing_says(tmp_path):
    store = IncidentStore.in_memory()
    incident_seed.seed_file(CSV_PATH, store)
    first = min(store.list(), key=lambda i: i.id)  # NXV-000001: 2024-01-18, ACCESS, CLOSED
    assert first.title == first.description == "Role permissions not updated after department change"
    assert (first.category, first.status, first.origin, first.branch) == ("technical_failure", "resolved", "customer", "central")
    assert first.created_at.isoformat() == "2024-01-18T00:00:00+00:00" == first.updated_at.isoformat()
    store.close()


@needs_csv
def test_seed_is_idempotent_and_survives_a_restart(tmp_path):
    path = f"sqlite:///{tmp_path / 'i.db'}"
    store = IncidentStore.open(path)
    incident_seed.seed_file(CSV_PATH, store)
    store.close()
    store = IncidentStore.open(path)
    again = incident_seed.seed_file(CSV_PATH, store)
    assert (again.inserted, again.already_loaded, len(again.rejected)) == (0, 96, 4)
    assert store.count() == 96
    store.close()


def test_seed_never_stores_or_reports_emails_and_title_is_cut_at_120(tmp_path):
    long_text = "x" * 150
    rows = [
        dict(ticket_id="NXV-000001", date="2024-02-01", client_company="Acme", category="BILLING", description=long_text,
             agent_id="AGT-01", status="OPEN", customer_email="secret.person@example.com", satisfaction_score=""),
        dict(ticket_id="NXV-000002", date="2024-02-01", client_company="Acme", category="BILLING", description="Valid text here",
             agent_id="AGT-01", status="OPEN", customer_email="not-an-email", satisfaction_score=""),
        dict(ticket_id="NXV-000003", date="2024-02-01", client_company="", category="BILLING", description="Valid text here",
             agent_id="AGT-01", status="CLOSED", customer_email="a@b.co", satisfaction_score=""),
    ]
    store = IncidentStore.in_memory()
    report = incident_seed.seed_rows(rows, store)
    assert report.inserted == 1 and [line for line, _ in report.rejected] == [3, 4]
    inc = store.list()[0]
    assert len(inc.title) == 120 and inc.description == long_text
    dump = repr(report) + inc.model_dump_json() + repr(store.list())
    assert "secret.person" not in dump and "example.com" not in dump


def test_seed_script_prints_a_summary_without_emails(tmp_path, capsys):
    if not CSV_PATH.exists():
        pytest.skip("incidents.csv test data not present")
    assert seed_incidents.main([str(CSV_PATH), "--database-url", f"sqlite:///{tmp_path / 'i.db'}"]) == 0
    out = capsys.readouterr().out
    assert "Inserted ............. 96" in out and "Rejected (invalid) ... 4" in out and "line " in out
    assert "@" not in out
    assert seed_incidents.main([str(CSV_PATH), "--database-url", f"sqlite:///{tmp_path / 'i.db'}"]) == 0
    assert "Inserted ............. 0" in capsys.readouterr().out


# ---- error-handling policy ----
def test_validation_errors_elsewhere_do_not_echo_the_submitted_value(client):
    res = client.post("/users", json={"email": "someone@example.com", "password": "pw7chrs"})
    assert res.status_code == 422
    assert "pw7chrs" not in res.text and '"input"' not in res.text and '"ctx"' not in res.text
    assert res.json()["detail"][0]["loc"] == ["body", "password"]


def test_missing_jwt_secret_is_a_503_not_a_misleading_401(client, monkeypatch):
    monkeypatch.setattr(auth, "SECRET_KEY", None)
    res = client.get(BASE)
    assert res.status_code == 503 and "unavailable" in res.json()["detail"]


def test_analysis_results_are_per_user(client):
    client.post("/users", json={"email": "other@example.com", "password": "password-123"})
    other = client.post("/auth/login", data={"username": "other@example.com", "password": "password-123"}).json()["access_token"]
    csv_bytes = b"ticket_id,date,client_company,category,description,agent_id,status,customer_email,satisfaction_score\n"
    assert client.post(f"{BASE}/analyze", files={"file": ("a.csv", csv_bytes, "text/csv")}).status_code == 200
    assert client.get(f"{BASE}/results/export").status_code == 200
    assert client.get(f"{BASE}/results/export", headers={"Authorization": f"Bearer {other}"}).status_code == 404


def test_incidents_answer_503_when_no_database_is_configured(tmp_path, monkeypatch):
    import database
    monkeypatch.setenv("SUPPLIERS_DB_PATH", str(tmp_path / "suppliers.json"))
    monkeypatch.setenv("AUTH_DB_PATH", str(tmp_path / "auth.json"))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    database.set_engine(None)
    with TestClient(api.app, raise_server_exceptions=False) as c:
        sign_in(c)
        res = c.get(BASE)
        assert res.status_code == 503 and "not configured" in res.json()["detail"]
        assert c.get("/api/health").status_code == 200  # the rest of the API keeps working


def test_startup_closes_stores_already_opened_when_a_later_one_fails(tmp_path, monkeypatch):
    from storage import StorageError
    (tmp_path / "auth.json").write_text("{not json", encoding="utf-8")
    monkeypatch.setenv("SUPPLIERS_DB_PATH", str(tmp_path / "suppliers.json"))
    monkeypatch.setenv("AUTH_DB_PATH", str(tmp_path / "auth.json"))
    closed = []
    real_close = IncidentStore.close
    monkeypatch.setattr(IncidentStore, "close", lambda self: (closed.append(1), real_close(self)))
    with pytest.raises(StorageError):
        with TestClient(api.app):
            pass
    assert closed == [1]


def test_seed_import_writes_the_incident_and_its_source_in_one_transaction(monkeypatch):
    from sqlmodel import Session
    store = IncidentStore.in_memory()
    record = {"title": "t", "description": "d", "category": "other", "status": "open", "origin": "customer",
              "branch": "central", "created_at": "2024-01-01T00:00:00+00:00", "updated_at": "2024-01-01T00:00:00+00:00"}
    with monkeypatch.context() as m:
        m.setattr(Session, "commit", lambda self: (_ for _ in ()).throw(OSError("connection lost")))
        with pytest.raises(OSError):
            store.import_historical("NXV-000001", record)
    assert store.count() == 0 and not store.has_imported("NXV-000001")  # nothing half-written, so a re-run cannot duplicate
    assert store.import_historical("NXV-000001", record) is not None
    assert store.import_historical("NXV-000001", record) is None  # the same ticket is never imported twice


# ---- reported_by ----
def test_reporter_is_recorded_from_the_signed_in_user(client):
    me = client.app.state.user_store.get_by_email("agent@example.com")
    inc = create(client)
    assert inc["reported_by"] == client.app.state.user_store.get_auth_user(me["id"])["uuid"]
    assert len(inc["reported_by"]) == 36
    assert client.get(f"{BASE}/{inc['id']}").json()["reported_by"] == inc["reported_by"]


def test_reporter_cannot_be_set_by_the_client(client):
    res = client.post(BASE, json={**NEW, "reported_by": "someone-else"})
    assert res.status_code == 400
    assert any(e["field"] == "reported_by" for e in res.json()["errors"])


def test_two_users_are_recorded_as_different_reporters(client):
    first = create(client)["reported_by"]
    client.post("/users", json={"email": "second@example.com", "password": "password-123"})
    token = client.post("/auth/login", data={"username": "second@example.com", "password": "password-123"}).json()["access_token"]
    other = client.post(BASE, json=NEW, headers={"Authorization": f"Bearer {token}"}).json()["reported_by"]
    assert other and other != first


def test_imported_history_has_no_reporter():
    store = IncidentStore.in_memory()
    record = {"title": "t", "description": "d", "category": "other", "status": "open", "origin": "customer",
              "branch": "central", "created_at": "2024-01-01T00:00:00+00:00", "updated_at": "2024-01-01T00:00:00+00:00"}
    assert store.import_historical("NXV-000001", record).reported_by is None
