"""TinyDB storage for the incident manager.

Same approach as supplier_store.py: one JSON file, one class, and nothing else
touches the database, so moving to Postgres later means replacing this file.
"""
from __future__ import annotations

import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from tinydb import TinyDB
from pydantic import ValidationError
from tinydb.storages import MemoryStorage

from incident_models import (
    BRANCHES, CATEGORIES, ORIGINS, STATUSES, Incident, IncidentIn, Summary, check_transition,
)

from storage import open_tinydb

log = logging.getLogger("nexova.incidents")
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "incidents.json"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class IncidentStore:
    def __init__(self, db: TinyDB, path: Optional[str] = None):
        self.path = path or "(in memory)"
        self._db = db
        self._table = db.table("incidents")
        # Source ids of imported CSV rows (duplicate control for the seed only; never part of an incident).
        self._imported = db.table("imported_sources")
        self._lock = threading.Lock()  # TinyDB is not thread-safe; FastAPI runs sync routes in a pool

    @classmethod
    def open(cls, path: Optional[str] = None) -> "IncidentStore":
        path = path or os.environ.get("INCIDENTS_DB_PATH") or str(DEFAULT_DB_PATH)
        return cls(open_tinydb(path, "incidents"), path)

    @classmethod
    def in_memory(cls) -> "IncidentStore":
        return cls(TinyDB(storage=MemoryStorage))

    def close(self) -> None:
        self._db.close()

    @staticmethod
    def _to_incident(doc) -> Incident:
        return Incident(id=doc.doc_id, **doc)

    def count(self) -> int:
        with self._lock:
            return len(self._table)

    def create(self, body: IncidentIn) -> Incident:
        now = _now().isoformat()
        doc = {**body.model_dump(mode="json"), "created_at": now, "updated_at": now}
        with self._lock:
            doc_id = self._table.insert(doc)
            return self._to_incident(self._table.get(doc_id=doc_id))

    def get(self, incident_id: int) -> Optional[Incident]:
        with self._lock:
            doc = self._table.get(doc_id=incident_id)
            return self._to_incident(doc) if doc else None

    def list(
        self,
        *,
        status: Optional[str] = None,
        origin: Optional[str] = None,
        branch: Optional[str] = None,
        category: Optional[str] = None,
    ) -> list[Incident]:
        """Newest first. Filters are combinable; an empty database gives an empty list."""
        with self._lock:
            docs = self._table.all()
        out = []
        for d in docs:
            if not (
                (status is None or d.get("status") == status)
                and (origin is None or d.get("origin") == origin)
                and (branch is None or d.get("branch") == branch)
                and (category is None or d.get("category") == category)
            ):
                continue
            try:
                out.append(self._to_incident(d))
            except ValidationError:
                # One damaged record must not take the whole list down; log it for the operator.
                log.error("Skipping incident %s: stored data no longer matches the model", d.doc_id)
        return sorted(out, key=lambda i: (i.created_at, i.id), reverse=True)

    def update_status(self, incident_id: int, new_status: str) -> Optional[Incident]:
        """Change the status and touch `updated_at`. None if unknown; TransitionError if not allowed."""
        with self._lock:
            doc = self._table.get(doc_id=incident_id)
            if doc is None:
                return None
            check_transition(doc["status"], new_status)
            self._table.update({"status": new_status, "updated_at": _now().isoformat()}, doc_ids=[incident_id])
            return self._to_incident(self._table.get(doc_id=incident_id))

    def summary(self) -> Summary:
        with self._lock:
            docs = self._table.all()

        def tally(field: str, allowed: tuple[str, ...]) -> dict[str, int]:
            counts = {value: 0 for value in allowed}
            for d in docs:
                value = d.get(field)
                if value in counts:  # a damaged record is not counted under an invented value
                    counts[value] += 1
            return counts

        return Summary(
            total=len(docs),
            by_status=tally("status", STATUSES),
            by_category=tally("category", CATEGORIES),
            by_origin=tally("origin", ORIGINS),
            by_branch=tally("branch", BRANCHES),
        )

    # ---- historical seed (scripts/seed_incidents.py) ----
    def has_imported(self, source_id: str) -> bool:
        with self._lock:
            return any(d["source_id"] == source_id for d in self._imported.all())

    def import_historical(self, source_id: str, record: dict) -> Optional[Incident]:
        """Insert a seed record unless `source_id` was already imported (then None).

        `record` holds the model fields with `created_at`/`updated_at` already set. The source id
        is kept in a separate table purely so re-running the seed never duplicates.
        """
        with self._lock:
            if any(d["source_id"] == source_id for d in self._imported.all()):
                return None
            doc_id = self._table.insert(record)
            try:
                self._imported.insert({"source_id": source_id})
            except Exception:
                # Two writes cannot be atomic in TinyDB: undo the first so a re-run never duplicates it.
                self._table.remove(doc_ids=[doc_id])
                raise
            return self._to_incident(self._table.get(doc_id=doc_id))
