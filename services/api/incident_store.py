"""Supabase Postgres storage for the incident manager (SQLModel).

Same public methods as the old TinyDB store, so the routes, the seed and the tests keep working;
nothing else touches the incidents tables. The engine is the shared one from database.py.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, col, create_engine, select

import models
from database import get_engine
from incident_models import (
    BRANCHES, CATEGORIES, ORIGINS, STATUSES, Incident, IncidentIn, Summary, check_transition,
)

log = logging.getLogger("nexova.incidents")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _utc(value: datetime) -> datetime:
    """Postgres returns aware datetimes; SQLite (tests) drops the zone. Everything stored is UTC."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _to_incident(row: models.IncidentRecord) -> Incident:
    data = row.model_dump()
    data["created_at"], data["updated_at"] = _utc(row.created_at), _utc(row.updated_at)
    return Incident(**data)


class IncidentStore:
    def __init__(self, engine: Optional[Engine] = None):
        self._engine = engine

    @classmethod
    def open(cls, database_url: Optional[str] = None) -> "IncidentStore":
        """The shared engine (DATABASE_URL), or the given URL (used by the seed script and tests).
        With no database configured the store still opens; every call then answers 503."""
        if database_url:
            engine = create_engine(database_url, pool_pre_ping=True)
            SQLModel.metadata.create_all(engine)
            return cls(engine)
        return cls()

    @classmethod
    def in_memory(cls) -> "IncidentStore":
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        SQLModel.metadata.create_all(engine)
        return cls(engine)

    @property
    def label(self) -> str:
        """Which database, for messages. Never the URL: it holds the password."""
        engine = self._engine or get_engine()
        return engine.dialect.name if engine else "(none)"

    def close(self) -> None:
        # The shared engine belongs to database.py; only an engine this store created is released.
        if self._engine is not None and self._engine is not get_engine():
            self._engine.dispose()

    def _session(self) -> Session:
        engine = self._engine or get_engine()
        if engine is None:
            raise HTTPException(503, "The incident database is not configured. Please try again later.")
        return Session(engine)

    def count(self) -> int:
        with self._session() as s:
            return int(s.exec(select(func.count()).select_from(models.IncidentRecord)).one())

    def create(self, body: IncidentIn, reported_by: Optional[str] = None) -> Incident:
        now = _now()
        row = models.IncidentRecord(**body.model_dump(mode="json"), reported_by=reported_by, created_at=now, updated_at=now)
        with self._session() as s:
            s.add(row)
            s.commit()
            s.refresh(row)
            return _to_incident(row)

    def get(self, incident_id: int) -> Optional[Incident]:
        with self._session() as s:
            row = s.get(models.IncidentRecord, incident_id)
            return _to_incident(row) if row else None

    def list(
        self,
        *,
        status: Optional[str] = None,
        origin: Optional[str] = None,
        branch: Optional[str] = None,
        category: Optional[str] = None,
    ) -> list[Incident]:
        """Newest first. Filters are combinable; an empty database gives an empty list."""
        query = select(models.IncidentRecord)
        for column, value in ((models.IncidentRecord.status, status), (models.IncidentRecord.origin, origin),
                              (models.IncidentRecord.branch, branch), (models.IncidentRecord.category, category)):
            if value is not None:
                query = query.where(column == value)
        query = query.order_by(col(models.IncidentRecord.created_at).desc(), col(models.IncidentRecord.id).desc())
        with self._session() as s:
            return [_to_incident(r) for r in s.exec(query).all()]

    def update_status(self, incident_id: int, new_status: str) -> Optional[Incident]:
        """Change the status and touch `updated_at`. None if unknown; TransitionError if not allowed."""
        with self._session() as s:
            # FOR UPDATE (Postgres): two people changing the same incident queue up instead of both passing the check.
            row = s.exec(select(models.IncidentRecord).where(models.IncidentRecord.id == incident_id).with_for_update()).first()
            if row is None:
                return None
            check_transition(row.status, new_status)
            row.status, row.updated_at = new_status, _now()
            s.add(row)
            s.commit()
            s.refresh(row)
            return _to_incident(row)

    def summary(self) -> Summary:
        def tally(column, allowed: tuple[str, ...]) -> dict[str, int]:
            counts = {value: 0 for value in allowed}
            with self._session() as s:
                for value, n in s.exec(select(column, func.count()).group_by(column)).all():
                    if value in counts:
                        counts[value] = int(n)
            return counts

        r = models.IncidentRecord
        return Summary(
            total=self.count(),
            by_status=tally(r.status, STATUSES),
            by_category=tally(r.category, CATEGORIES),
            by_origin=tally(r.origin, ORIGINS),
            by_branch=tally(r.branch, BRANCHES),
        )

    # ---- historical seed (scripts/seed_incidents.py) ----
    def has_imported(self, source_id: str) -> bool:
        with self._session() as s:
            return s.get(models.IncidentImportSource, source_id) is not None

    def import_historical(self, source_id: str, record: dict) -> Optional[Incident]:
        """Insert a seed record unless `source_id` was already imported (then None).

        `record` holds the model fields with ISO `created_at`/`updated_at`. The incident and its source id are
        written in ONE transaction, so a failure leaves neither, and re-running the seed never duplicates.
        """
        row = models.IncidentRecord(
            **{**record, "created_at": datetime.fromisoformat(record["created_at"]), "updated_at": datetime.fromisoformat(record["updated_at"])}
        )
        with self._session() as s:
            if s.get(models.IncidentImportSource, source_id) is not None:
                return None
            s.add(row)
            s.add(models.IncidentImportSource(source_id=source_id))
            try:
                s.commit()
            except IntegrityError:  # another run imported the same ticket first
                s.rollback()
                return None
            s.refresh(row)
            return _to_incident(row)
