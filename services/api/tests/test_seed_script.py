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
    db = tmp_path / "i.json"
    assert seed_incidents.main([str(bad), "--db", str(db)]) == 1
    err = capsys.readouterr().err
    assert "not a readable UTF-8 CSV" in err and "Traceback" not in err
    assert not db.exists()  # failed while reading: the database was never opened
    assert seed_incidents.main([str(tmp_path / "missing.csv"), "--db", str(db)]) == 1
    assert seed_incidents.main([str(tmp_path), "--db", str(db)]) == 1  # a directory: OSError, not a traceback


def test_seed_script_strict_flag_and_corrupt_database(tmp_path, capsys):
    if not CSV_PATH.exists():
        pytest.skip("incidents.csv test data not present")
    db = tmp_path / "i.json"
    assert seed_incidents.main([str(CSV_PATH), "--db", str(db)]) == 0
    assert seed_incidents.main([str(CSV_PATH), "--db", str(db), "--strict"]) == 3  # 4 rows are always rejected
    capsys.readouterr()
    db.write_text("{not json", encoding="utf-8")
    assert seed_incidents.main([str(CSV_PATH), "--db", str(db)]) == 1
    assert "corrupt" in capsys.readouterr().err
