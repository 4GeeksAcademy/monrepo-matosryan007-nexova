import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent.parent / "scripts"))

import shared_path  # noqa: E402,F401
import seed_incidents  # noqa: E402

CSV_PATH = ROOT.parent / "data-analysis-utility" / "incidents.csv"


def test_seed_script_reports_bad_files_cleanly_and_writes_nothing(tmp_path, capsys):
    bad = tmp_path / "bad.csv"
    bad.write_bytes(b"ticket_id,date,client_company,category,description,agent_id,status,customer_email,satisfaction_score\n\xff\xfe\x00bad\n")
    db = tmp_path / "i.db"
    url = f"sqlite:///{db}"
    assert seed_incidents.main([str(bad), "--database-url", url]) == 1
    err = capsys.readouterr().err
    assert "not a readable UTF-8 CSV" in err and "Traceback" not in err
    assert not db.exists()  # failed while reading: the database was never opened
    assert seed_incidents.main([str(tmp_path / "missing.csv"), "--database-url", url]) == 1
    assert seed_incidents.main([str(tmp_path), "--database-url", url]) == 1  # a directory: OSError, not a traceback


def test_seed_script_strict_flag_and_unreachable_database(tmp_path, capsys):
    if not CSV_PATH.exists():
        pytest.skip("incidents.csv test data not present")
    url = f"sqlite:///{tmp_path / 'i.db'}"
    assert seed_incidents.main([str(CSV_PATH), "--database-url", url]) == 0
    assert seed_incidents.main([str(CSV_PATH), "--database-url", url, "--strict"]) == 3  # 4 rows are always rejected
    capsys.readouterr()
    assert seed_incidents.main([str(CSV_PATH), "--database-url", f"sqlite:///{tmp_path / 'no' / 'such' / 'i.db'}"]) == 1
    err = capsys.readouterr().err
    assert "cannot reach or prepare the database" in err and "Traceback" not in err


def test_seed_script_needs_a_database_url(tmp_path, monkeypatch, capsys):
    if not CSV_PATH.exists():
        pytest.skip("incidents.csv test data not present")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert seed_incidents.main([str(CSV_PATH)]) == 1
    assert "DATABASE_URL is not set" in capsys.readouterr().err
