"""The two databases of the API.

- TinyDB (users, profiles, suppliers, incidents): opened in `main.lifespan`, reached through
  `get_user_store`. Unchanged.
- Supabase Postgres via SQLModel (inventory): the engine is built from `DATABASE_URL`;
  `get_db` yields one session per request.

Without `DATABASE_URL` the API still starts; only the /inventory routes answer 503.
"""
from __future__ import annotations

import logging
import os
from collections.abc import Iterator

from fastapi import HTTPException, Request
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from user_store import UserStore

log = logging.getLogger("nexova.database")

_engine: Engine | None = None


def database_url() -> str | None:
    url = os.getenv("DATABASE_URL", "").strip()
    return normalize_url(url) if url else None


def normalize_url(url: str) -> str:
    # Supabase shows "postgresql://" (some tools "postgres://"). SQLAlchemy 2.1 would pick the psycopg 3
    # driver for that, but this project installs psycopg2, so the driver is named explicitly.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg2://" + url.removeprefix(prefix)
    return url


def set_engine(engine: Engine | None) -> None:
    """Replace the engine (tests use an in-memory SQLite one)."""
    global _engine
    _engine = engine


def get_engine() -> Engine | None:
    """The shared engine, built on first use. None when DATABASE_URL is not set."""
    global _engine
    if _engine is None:
        url = database_url()
        if url is None:
            return None
        # pool_pre_ping: Supabase closes idle connections; reconnect instead of failing a request.
        _engine = create_engine(url, pool_pre_ping=True)
    return _engine


def create_db_and_tables() -> bool:
    """Create the inventory tables if missing. False (and a log line) if there is no database."""
    import models  # noqa: F401  (registers the tables on SQLModel.metadata)

    engine = get_engine()
    if engine is None:
        log.error("DATABASE_URL is not set: the /inventory routes will answer 503.")
        return False
    SQLModel.metadata.create_all(engine)
    return True


def get_db() -> Iterator[Session]:
    engine = get_engine()
    if engine is None:
        raise HTTPException(503, "The inventory database is not configured. Please try again later.")
    with Session(engine) as session:
        yield session


def get_user_store(request: Request) -> UserStore:
    """The TinyDB users database (the only place users live)."""
    return UserStore.from_request(request)
