import pytest


@pytest.fixture(autouse=True)
def _isolated_incidents_db(tmp_path_factory, monkeypatch):
    """Keep every test off the real services/api/data/incidents.json."""
    monkeypatch.setenv("INCIDENTS_DB_PATH", str(tmp_path_factory.mktemp("incidents") / "incidents.json"))
