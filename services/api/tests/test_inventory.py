import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import auth  # noqa: E402
import database  # noqa: E402
import inventory_seed  # noqa: E402
import main as api  # noqa: E402
import models  # noqa: E402
from models import Asset, AssetExit  # noqa: E402


@pytest.fixture
def engine():
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SQLModel.metadata.create_all(eng)
    database.set_engine(eng)
    yield eng
    database.set_engine(None)


@pytest.fixture
def client(tmp_path, monkeypatch, engine):
    monkeypatch.setenv("SUPPLIERS_DB_PATH", str(tmp_path / "suppliers.json"))
    monkeypatch.setenv("AUTH_DB_PATH", str(tmp_path / "auth.json"))
    monkeypatch.setenv("INCIDENTS_DB_PATH", str(tmp_path / "incidents.json"))
    monkeypatch.setattr(auth, "SECRET_KEY", "test-secret")
    with TestClient(api.app, raise_server_exceptions=False) as c:
        c.post("/users", json={"email": "ops@example.com", "password": "password-123"})
        token = c.post("/auth/login", data={"username": "ops@example.com", "password": "password-123"}).json()["access_token"]
        c.headers["Authorization"] = f"Bearer {token}"
        yield c


def seeded(engine):
    with Session(engine) as s:
        assert inventory_seed.seed_inventory(s) is True


def stock(client):
    return {a["sku"]: a["current_stock"] for a in client.get("/inventory/products").json()}


def new_asset(client, sku="NXV-TEST-001", office="Valencia"):
    r = client.post("/inventory/products", json={"name": "Test laptop", "sku": sku, "category": "hardware", "office": office})
    assert r.status_code == 201, r.text
    return r.json()


def test_requires_sign_in(client):
    client.headers.pop("Authorization")
    assert client.get("/inventory/products").status_code == 401


def test_seed_stock_is_entries_minus_exits(client, engine):
    seeded(engine)
    assert stock(client) == {
        "NXV-IT-001": 12, "NXV-IT-002": 6, "NXV-PER-001": 21, "NXV-PER-002": 12, "NXV-OFF-001": 28, "NXV-TRN-001": 22,
    }


def test_seed_is_idempotent(engine):
    seeded(engine)
    with Session(engine) as s:
        assert inventory_seed.seed_inventory(s) is False
        assert len(s.exec(select(Asset)).all()) == 6


def test_new_asset_starts_at_zero_and_sku_is_unique(client):
    asset = new_asset(client)
    assert asset["current_stock"] == 0 and asset["office"] == "Valencia"
    assert client.post("/inventory/products", json={"name": "x", "sku": "NXV-TEST-001", "category": "hardware", "office": "Miami"}).status_code == 409


def test_stock_cannot_be_set_directly(client):
    r = client.post("/inventory/products", json={"name": "x", "sku": "S1", "category": "hardware", "office": "Miami", "current_stock": 99})
    assert r.status_code == 422
    assert "current_stock" not in models.Asset.model_fields


def test_invalid_category_and_office_are_rejected(client):
    base = {"name": "x", "sku": "S1", "category": "hardware", "office": "Miami"}
    assert client.post("/inventory/products", json={**base, "category": "food"}).status_code == 422
    assert client.post("/inventory/products", json={**base, "office": "Madrid"}).status_code == 422


def test_get_one_and_unknown_asset(client):
    asset = new_asset(client)
    assert client.get(f"/inventory/products/{asset['id']}").json()["sku"] == "NXV-TEST-001"
    assert client.get("/inventory/products/9999").status_code == 404


def test_inbound_adds_and_outbound_removes_stock(client):
    asset = new_asset(client)
    r = client.post("/inventory/orders/inbound", json={"asset_id": asset["id"], "quantity": 10, "supplier": "TechDistrib", "office": "Valencia"})
    assert r.status_code == 201
    entry = r.json()
    assert entry["asset"]["sku"] == "NXV-TEST-001" and entry["created_at"]
    r = client.post("/inventory/orders/outbound", json={"asset_id": asset["id"], "quantity": 4, "exit_type": "allocation", "assigned_to": "Ana", "office": "Valencia"})
    assert r.status_code == 201
    assert client.get(f"/inventory/products/{asset['id']}").json()["current_stock"] == 6


def test_user_uuid_comes_from_the_signed_in_tinydb_user(client):
    asset = new_asset(client)
    body = {"asset_id": asset["id"], "quantity": 1, "supplier": "S", "office": "Miami"}
    first = client.post("/inventory/orders/inbound", json=body).json()["user_uuid"]
    assert len(first) == 36
    assert client.post("/inventory/orders/inbound", json={**body, "user_uuid": "forged"}).status_code == 422
    assert client.post("/inventory/orders/inbound", json=body).json()["user_uuid"] == first


def test_exit_over_stock_is_400_and_writes_nothing(client, engine):
    asset = new_asset(client)
    client.post("/inventory/orders/inbound", json={"asset_id": asset["id"], "quantity": 3, "supplier": "S", "office": "Valencia"})
    r = client.post("/inventory/orders/outbound", json={"asset_id": asset["id"], "quantity": 4, "exit_type": "consumption", "office": "Valencia"})
    assert r.status_code == 400
    assert r.json()["detail"] == "Insufficient stock for asset 'Test laptop'. Available: 3, requested: 4."
    with Session(engine) as s:
        assert s.exec(select(AssetExit)).all() == []
    assert client.get(f"/inventory/products/{asset['id']}").json()["current_stock"] == 3


def test_exit_of_exactly_the_stock_is_allowed(client):
    asset = new_asset(client)
    client.post("/inventory/orders/inbound", json={"asset_id": asset["id"], "quantity": 3, "supplier": "S", "office": "Valencia"})
    r = client.post("/inventory/orders/outbound", json={"asset_id": asset["id"], "quantity": 3, "exit_type": "consumption", "office": "Valencia"})
    assert r.status_code == 201
    assert client.get(f"/inventory/products/{asset['id']}").json()["current_stock"] == 0


@pytest.mark.parametrize("extra", [
    {"exit_type": "allocation"},                                   # allocation without assigned_to
    {"exit_type": "allocation", "assigned_to": "   "},             # blank counts as missing
    {"exit_type": "consumption", "assigned_to": "Ana"},            # consumption with assigned_to
    {"exit_type": "loan", "assigned_to": "Ana"},                   # unknown type
])
def test_assigned_to_rule(client, extra):
    asset = new_asset(client)
    client.post("/inventory/orders/inbound", json={"asset_id": asset["id"], "quantity": 5, "supplier": "S", "office": "Valencia"})
    r = client.post("/inventory/orders/outbound", json={"asset_id": asset["id"], "quantity": 1, "office": "Valencia", **extra})
    assert r.status_code == 422
    assert "Ana" not in r.text  # the submitted value is not echoed back


@pytest.mark.parametrize("quantity", [0, -1])
def test_quantity_must_be_positive(client, quantity):
    asset = new_asset(client)
    assert client.post("/inventory/orders/inbound", json={"asset_id": asset["id"], "quantity": quantity, "supplier": "S", "office": "Miami"}).status_code == 422


def test_orders_for_unknown_asset_are_404(client):
    assert client.post("/inventory/orders/inbound", json={"asset_id": 99, "quantity": 1, "supplier": "S", "office": "Miami"}).status_code == 404
    assert client.post("/inventory/orders/outbound", json={"asset_id": 99, "quantity": 1, "exit_type": "consumption", "office": "Miami"}).status_code == 404


def test_list_orders_has_entries_and_exits_with_asset_data(client, engine):
    seeded(engine)
    data = client.get("/inventory/orders").json()
    assert len(data["entries"]) == 7 and len(data["exits"]) == 5
    assert {"id", "name", "sku", "category", "office"} <= set(data["entries"][0]["asset"])
    assert {x["exit_type"] for x in data["exits"]} == {"allocation", "consumption"}
    assert all(x["assigned_to"] is None for x in data["exits"] if x["exit_type"] == "consumption")


def test_database_enforces_foreign_key_and_checks(engine):
    """The database itself refuses bad rows, even when the API layer is bypassed."""
    from sqlalchemy import event
    from sqlalchemy.exc import IntegrityError

    @event.listens_for(engine, "connect")
    def _fk_on(conn, _):  # SQLite ignores foreign keys unless asked; Postgres always enforces them
        conn.execute("PRAGMA foreign_keys=ON")

    with engine.connect() as raw:
        raw.exec_driver_sql("PRAGMA foreign_keys=ON")
        with pytest.raises(IntegrityError):
            raw.exec_driver_sql("INSERT INTO asset_entries (asset_id, quantity, supplier, office, created_at, user_uuid) VALUES (999, 1, 's', 'Miami', '2026-01-01', 'u')")
        raw.rollback()
        raw.exec_driver_sql("INSERT INTO assets (name, sku, category, office) VALUES ('a', 's', 'hardware', 'Miami')")
        with pytest.raises(IntegrityError):
            raw.exec_driver_sql("INSERT INTO asset_exits (asset_id, quantity, exit_type, assigned_to, office, created_at, user_uuid) VALUES (1, 1, 'allocation', NULL, 'Miami', '2026-01-01', 'u')")


def test_missing_database_url_answers_503(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPPLIERS_DB_PATH", str(tmp_path / "s.json"))
    monkeypatch.setenv("AUTH_DB_PATH", str(tmp_path / "a.json"))
    monkeypatch.setenv("INCIDENTS_DB_PATH", str(tmp_path / "i.json"))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(auth, "SECRET_KEY", "test-secret")
    database.set_engine(None)
    with TestClient(api.app, raise_server_exceptions=False) as c:
        c.post("/users", json={"email": "ops@example.com", "password": "password-123"})
        token = c.post("/auth/login", data={"username": "ops@example.com", "password": "password-123"}).json()["access_token"]
        r = c.get("/inventory/products", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 503
        assert c.get("/api/health").status_code == 200  # TinyDB features keep working


def test_database_url_normalised(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@h:5432/db")
    assert database.database_url() == "postgresql+psycopg2://u:p@h:5432/db"
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@h:5432/db")
    assert database.database_url() == "postgresql+psycopg2://u:p@h:5432/db"
