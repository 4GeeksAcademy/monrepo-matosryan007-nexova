"""Presentation helpers shared by the CLI and the API (no I/O of customer data)."""
from __future__ import annotations

import csv
import io

from analysis import AnalysisResult
import shared_path  # noqa: F401  (puts packages/shared on sys.path)
from nexova_shared.incident_csv import RULE_LABELS, Rule

SCORE_LABELS = {
    1: "Very dissatisfied",
    2: "Dissatisfied",
    3: "Neutral",
    4: "Satisfied",
    5: "Very satisfied",
}
# These four always show (as in the briefing); the others only when non-zero.
ALWAYS_SHOWN = (
    Rule.MISSING_CLIENT_COMPANY,
    Rule.INVALID_CATEGORY,
    Rule.INVALID_EMAIL,
    Rule.CLOSED_NO_SCORE,
)
EXPORT_HEADER = ["section", "metric", "value", "percent_of_valid"]


def pct(count: int, total: int) -> float:
    return 100 * count / total if total else 0.0


def invalid_rows(result: AnalysisResult) -> list[tuple[Rule, int]]:
    return [
        (rule, count)
        for rule, count in result.invalid_by_rule.items()
        if rule in ALWAYS_SHOWN or count > 0
    ]


def export_rows(result: AnalysisResult) -> list[tuple[str, str, str, str]]:
    """One metric per row: (section, metric, value, percent_of_valid)."""
    valid = result.valid_records
    rows = [
        ("Summary", "Total records", str(result.total_records), ""),
        ("Summary", "Valid records", str(valid), ""),
        ("Summary", "Invalid records", str(result.invalid_records), ""),
    ]
    rows += [("Invalid records", RULE_LABELS[r], str(n), "") for r, n in invalid_rows(result)]
    rows += [("Category", c.value, str(n), f"{pct(n, valid):.1f}") for c, n in result.by_category.items()]
    rows += [("Status", s.value, str(n), f"{pct(n, valid):.1f}") for s, n in result.by_status.items()]
    rows += [
        ("Satisfaction", "Closed tickets", str(result.closed_valid), ""),
        ("Satisfaction", "Scored tickets", str(result.scored_closed), ""),
        (
            "Satisfaction",
            "Average score",
            f"{result.average_score:.2f}" if result.average_score is not None else "",
            "",
        ),
    ]
    rows += [
        ("Satisfaction", f"Score {s} ({SCORE_LABELS[s]})", str(n), "")
        for s, n in result.score_counts.items()
    ]
    return rows


def export_csv_text(result: AnalysisResult) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(EXPORT_HEADER)
    writer.writerows(export_rows(result))
    return buffer.getvalue()
