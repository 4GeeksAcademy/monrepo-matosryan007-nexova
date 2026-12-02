"""Read an incidents CSV, validate it and compute the support-ticket metrics.

This module has no console I/O so the future API can reuse it as-is.
"""
from __future__ import annotations

import csv
import io
from collections import Counter
from pathlib import Path
from typing import Iterable, Optional

from pydantic import BaseModel

from models import Category, Rule, Status, validate_row

REQUIRED_COLUMNS = (
    "ticket_id", "date", "client_company", "category", "description",
    "agent_id", "status", "customer_email", "satisfaction_score",
)


class MissingColumnsError(ValueError):
    """The CSV header lacks required columns (column names are not sensitive)."""


class AnalysisResult(BaseModel):
    source_file: str
    total_records: int
    valid_records: int
    invalid_records: int
    invalid_by_rule: dict[Rule, int]
    by_category: dict[Category, int]
    by_status: dict[Status, int]
    closed_valid: int
    scored_closed: int
    average_score: Optional[float]
    score_counts: dict[int, int]


def analyze_rows(rows: Iterable[dict], source_file: str = "") -> AnalysisResult:
    total = valid = 0
    rule_counts: Counter = Counter()
    categories: Counter = Counter()
    statuses: Counter = Counter()
    scores: Counter = Counter()
    seen_ids: set[str] = set()

    for row in rows:
        total += 1
        incident, rules = validate_row(row)
        ticket_id = (row.get("ticket_id") or "").strip()
        if ticket_id:
            if ticket_id in seen_ids and Rule.DUPLICATE_TICKET_ID not in rules:
                rules.append(Rule.DUPLICATE_TICKET_ID)
            seen_ids.add(ticket_id)
        if rules:
            rule_counts.update(rules)
            continue
        valid += 1
        categories[incident.category] += 1
        statuses[incident.status] += 1
        if incident.status == Status.CLOSED and incident.satisfaction_score is not None:
            scores[incident.satisfaction_score] += 1

    scored = sum(scores.values())
    average = sum(s * n for s, n in scores.items()) / scored if scored else None
    return AnalysisResult(
        source_file=source_file,
        total_records=total,
        valid_records=valid,
        invalid_records=total - valid,
        invalid_by_rule={rule: rule_counts.get(rule, 0) for rule in Rule},
        by_category={c: categories.get(c, 0) for c in Category},
        by_status={s: statuses.get(s, 0) for s in Status},
        closed_valid=statuses.get(Status.CLOSED, 0),
        scored_closed=scored,
        average_score=average,
        score_counts={n: scores.get(n, 0) for n in range(1, 6)},
    )


def analyze_file(path: str | Path) -> AnalysisResult:
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise MissingColumnsError(", ".join(missing))
        return analyze_rows(reader, source_file=path.name)


def analyze_bytes(data: bytes, source_file: str = "") -> AnalysisResult:
    """Analyse an uploaded CSV held in memory (nothing is written to disk).

    Raises MissingColumnsError or UnicodeDecodeError / csv.Error for bad files.
    """
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise MissingColumnsError(", ".join(missing))
    return analyze_rows(reader, source_file=source_file)
