import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent  # services/api
REPO = ROOT.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(REPO / "scripts"))

import analyze  # noqa: E402
import shared_path  # noqa: E402,F401
from analysis import analyze_file, analyze_rows  # noqa: E402
from nexova_shared.incident_csv import Category, MissingColumnsError, Rule, Status  # noqa: E402

CSV_PATH = REPO / "services" / "data-analysis-utility" / "incidents.csv"
needs_csv = pytest.mark.skipif(not CSV_PATH.exists(), reason="incidents.csv test data not present")


def good_row(**overrides):
    row = {
        "ticket_id": "NXV-000001", "date": "2024-01-05", "client_company": "Acme",
        "category": "BILLING", "description": "Invoice is wrong", "agent_id": "AGT-07",
        "status": "OPEN", "customer_email": "someone@example.com", "satisfaction_score": "",
    }
    row.update(overrides)
    return row


def rules_for(**overrides):
    result = analyze_rows([good_row(**overrides)])
    return {r for r, n in result.invalid_by_rule.items() if n}


# --- Expected values from the briefing ------------------------------------

@needs_csv
def test_briefing_expected_numbers():
    r = analyze_file(CSV_PATH)
    assert (r.total_records, r.valid_records, r.invalid_records) == (100, 96, 4)
    assert {k: v for k, v in r.invalid_by_rule.items() if v} == {
        Rule.MISSING_CLIENT_COMPANY: 1, Rule.INVALID_CATEGORY: 1,
        Rule.INVALID_EMAIL: 1, Rule.CLOSED_NO_SCORE: 1,
    }
    assert r.by_category == {Category.TECHNICAL: 28, Category.BILLING: 18, Category.ACCESS: 21,
                             Category.HR_QUERY: 17, Category.COMPLAINT: 12}
    assert r.by_status == {Status.OPEN: 27, Status.CLOSED: 56, Status.DISCARDED: 13}
    assert r.score_counts == {1: 2, 2: 5, 3: 10, 4: 22, 5: 17}
    assert (r.scored_closed, r.closed_valid) == (56, 56)
    assert f"{r.average_score:.2f}" == "3.84"


@needs_csv
def test_report_text_matches_briefing():
    text = analyze.render_report(analyze_file(CSV_PATH))
    for expected in ("28  (29.2%)", "18  (18.8%)", "21  (21.9%)", "17  (17.7%)", "12  (12.5%)",
                     "27  (28.1%)", "56  (58.3%)", "13  (13.5%)",
                     "Scored tickets: 56 of 56", "Average score: 3.84 / 5.00"):
        assert expected in text


# --- Privacy: no customer email in any output ------------------------------

@needs_csv
def test_no_email_in_any_output(tmp_path, capsys):
    with CSV_PATH.open(encoding="utf-8-sig", newline="") as fh:
        emails = {r["customer_email"].strip() for r in csv.DictReader(fh) if r["customer_email"].strip()}
    out = tmp_path / "out.csv"
    assert analyze.main([str(CSV_PATH), "--export", "-o", str(out)]) == 0
    captured = capsys.readouterr()
    everything = captured.out + captured.err + out.read_text(encoding="utf-8")
    assert emails, "test data should contain emails"
    assert not [e for e in emails if e in everything]
    assert "@" not in everything


def test_invalid_email_value_never_leaks(capsys):
    secret = "secret.person-at-example"  # invalid: no @
    result = analyze_rows([good_row(customer_email=secret)])
    assert result.invalid_by_rule[Rule.INVALID_EMAIL] == 1
    assert secret not in analyze.render_report(result)
    assert secret not in repr(result)


# --- Rules -----------------------------------------------------------------

def test_valid_row_has_no_rules():
    assert rules_for() == set()


@pytest.mark.parametrize("overrides, rule", [
    ({"client_company": ""}, Rule.MISSING_CLIENT_COMPANY),
    ({"client_company": "   "}, Rule.MISSING_CLIENT_COMPANY),
    ({"category": ""}, Rule.INVALID_CATEGORY),
    ({"category": "SALES"}, Rule.INVALID_CATEGORY),
    ({"description": ""}, Rule.INVALID_DESCRIPTION),
    ({"description": "abcd"}, Rule.INVALID_DESCRIPTION),
    ({"agent_id": ""}, Rule.INVALID_AGENT_ID),
    ({"agent_id": "AGT-7"}, Rule.INVALID_AGENT_ID),
    ({"customer_email": ""}, Rule.INVALID_EMAIL),
    ({"customer_email": "no-at-sign"}, Rule.INVALID_EMAIL),
    ({"status": "CLOSED", "satisfaction_score": ""}, Rule.CLOSED_NO_SCORE),
    ({"status": "CLOSED", "satisfaction_score": "0"}, Rule.SCORE_OUT_OF_RANGE),
    ({"status": "CLOSED", "satisfaction_score": "6"}, Rule.SCORE_OUT_OF_RANGE),
    ({"status": "CLOSED", "satisfaction_score": "abc"}, Rule.SCORE_OUT_OF_RANGE),
    ({"status": "OPEN", "satisfaction_score": "9"}, Rule.SCORE_OUT_OF_RANGE),
    ({"ticket_id": "X-1"}, Rule.INVALID_FORMAT),
    ({"date": "05/01/2024"}, Rule.INVALID_FORMAT),
    ({"status": "PENDING"}, Rule.INVALID_FORMAT),
])
def test_each_rule_triggers_alone(overrides, rule):
    assert rules_for(**overrides) == {rule}


def test_open_and_discarded_do_not_need_score():
    assert rules_for(status="OPEN") == set()
    assert rules_for(status="DISCARDED") == set()


def test_row_breaking_two_rules_counts_once_as_invalid_and_in_each_rule():
    result = analyze_rows([good_row(client_company="", category="")])
    assert result.invalid_records == 1
    assert result.invalid_by_rule[Rule.MISSING_CLIENT_COMPANY] == 1
    assert result.invalid_by_rule[Rule.INVALID_CATEGORY] == 1


def test_duplicate_ticket_id_flagged():
    result = analyze_rows([good_row(), good_row()])
    assert (result.valid_records, result.invalid_by_rule[Rule.DUPLICATE_TICKET_ID]) == (1, 1)


def test_short_row_with_missing_cells_is_invalid_not_a_crash():
    result = analyze_rows([{"ticket_id": "NXV-000002", "customer_email": None}])
    assert result.invalid_records == 1


def test_missing_columns_raise(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("ticket_id,date\nNXV-000001,2024-01-01\n", encoding="utf-8")
    with pytest.raises(MissingColumnsError):
        analyze_file(path)


def test_export_has_one_metric_per_row(tmp_path):
    out = tmp_path / "out.csv"
    analyze.write_export(analyze_rows([good_row()]), out)
    rows = list(csv.reader(out.open(encoding="utf-8")))
    assert rows[0] == ["section", "metric", "value", "percent_of_valid"]
    assert all(len(r) == 4 for r in rows)
    assert ["Summary", "Valid records", "1", ""] in rows
