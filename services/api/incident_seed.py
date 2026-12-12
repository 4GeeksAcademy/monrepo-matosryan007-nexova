"""Historical seed: analyzer CSV -> incident manager records.

Used by scripts/seed_incidents.py. Kept here (not in the script) so it can be
tested and so the validation stays the single implementation in models.py,
the same one the CSV analyzer uses.

Privacy: customer_email is validated but never copied into a record, a report
or a message. Invalid rows are reported by line number and rule only.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional

import shared_path  # noqa: F401  (puts packages/shared on sys.path)
from incident_store import IncidentStore
from nexova_shared.incident_csv import RULE_LABELS, Incident as CsvIncident, check_columns, validate_row

TITLE_MAX = 120

# CSV -> manager (services/incident-manager/BRIEFING.md)
STATUS_MAP = {"OPEN": "open", "CLOSED": "resolved", "DISCARDED": "discarded"}
CATEGORY_MAP = {
    "TECHNICAL": "technical_failure",
    "BILLING": "process_error",
    "ACCESS": "technical_failure",
    "HR_QUERY": "process_error",
    "COMPLAINT": "client_complaint",
}


@dataclass
class SeedReport:
    total: int = 0
    inserted: int = 0
    already_loaded: int = 0
    rejected: list[tuple[int, str]] = field(default_factory=list)  # (CSV line number, reason)


def transform(row: CsvIncident, raw_description: str) -> Optional[dict]:
    """Map a validated CSV row to a manager record, or None if it cannot be mapped
    (empty title after trimming)."""
    title = raw_description.strip()[:TITLE_MAX].strip()
    if not title:
        return None
    created = datetime(row.date.year, row.date.month, row.date.day, tzinfo=timezone.utc).isoformat()
    return {
        "title": title,
        "description": raw_description,  # verbatim
        "category": CATEGORY_MAP[row.category.value],
        "status": STATUS_MAP[row.status.value],
        "origin": "customer",
        "branch": "central",  # the CSV has no office field
        "created_at": created,
        "updated_at": created,
    }


def seed_rows(rows: Iterable[dict], store: IncidentStore) -> SeedReport:
    report = SeedReport()
    seen_in_file: set[str] = set()
    for line, row in enumerate(rows, start=2):  # line 1 is the header
        report.total += 1
        incident, rules = validate_row(row)
        if incident is None:
            report.rejected.append((line, "; ".join(RULE_LABELS[r] for r in rules)))
            continue
        record = transform(incident, row.get("description") or "")
        if record is None:
            report.rejected.append((line, "Empty title after trimming"))
            continue
        ticket_id = incident.ticket_id
        if ticket_id in seen_in_file or store.has_imported(ticket_id):
            report.already_loaded += 1
            seen_in_file.add(ticket_id)
            continue
        seen_in_file.add(ticket_id)
        if store.import_historical(ticket_id, record) is None:  # lost a race with another run
            report.already_loaded += 1
        else:
            report.inserted += 1
    return report


def read_rows(path: str | Path) -> list[dict]:
    """The whole CSV in memory. Decoding and parsing errors (UnicodeDecodeError, csv.Error) surface here,
    before anything is written, so a bad file never leaves a half-loaded database."""
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        check_columns(reader.fieldnames)
        return list(reader)


def seed_file(path: str | Path, store: IncidentStore) -> SeedReport:
    return seed_rows(read_rows(path), store)
