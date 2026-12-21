import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import database  # noqa: E402
import models  # noqa: E402,F401  (registers every table)
from sqlalchemy.pool import StaticPool  # noqa: E402
from sqlmodel import SQLModel, create_engine  # noqa: E402


@pytest.fixture(autouse=True)
def _isolated_databases(tmp_path_factory, monkeypatch):
    """Keep every test off the real services/api/data/*.json files and give it a signing key."""
    monkeypatch.setenv("AUTH_DB_PATH", str(tmp_path_factory.mktemp("auth") / "auth.json"))
    monkeypatch.setattr(auth, "SECRET_KEY", "test-secret")
    # Incidents and inventory live in Postgres; tests use a private in-memory SQLite database each.
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)
    database.set_engine(engine)
    yield
    database.set_engine(None)


def sign_in(client, email="tester@example.com", password="password-123"):
    """Register (if new) and log in; the bearer token is then sent on every call of this client."""
    client.post("/users", json={"email": email, "password": password})
    token = client.post("/auth/login", data={"username": email, "password": password}).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client
