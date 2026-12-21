"""ORM tables of the inventory (Supabase Postgres, SQLModel).

There is NO user table here: `user_uuid` points at a TinyDB user and is not a foreign key.
`current_stock` is NOT a column; it is always computed from the entries and exits.
Constraints live in the database too (CHECK, UNIQUE, FOREIGN KEY), not only in Python.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Column, DateTime
from sqlmodel import Field, SQLModel

from incident_models import BRANCHES, CATEGORIES as INCIDENT_CATEGORIES, ORIGINS, STATUSES

CATEGORIES = ("hardware", "peripherals", "office_supplies", "training_materials")
OFFICES = ("Valencia", "Miami")
EXIT_TYPES = ("allocation", "consumption")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Asset(SQLModel, table=True):
    __tablename__ = "assets"
    __table_args__ = (
        CheckConstraint(_in("category", CATEGORIES), name="ck_assets_category"),
        CheckConstraint(_in("office", OFFICES), name="ck_assets_office"),
    )

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(min_length=1, max_length=40, unique=True, index=True)
    category: str
    office: str


class AssetEntry(SQLModel, table=True):
    """A purchase or supplier delivery received by Nexova (adds stock)."""
    __tablename__ = "asset_entries"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_asset_entries_quantity"),
        CheckConstraint(_in("office", OFFICES), name="ck_asset_entries_office"),
    )

    id: int | None = Field(default=None, primary_key=True)
    asset_id: int = Field(foreign_key="assets.id", index=True)
    quantity: int
    supplier: str = Field(min_length=1, max_length=200)
    office: str
    created_at: datetime = Field(default_factory=_now)
    user_uuid: str = Field(max_length=36)  # TinyDB user; deliberately not a foreign key


class AssetExit(SQLModel, table=True):
    """An allocation to an employee or a consumption event (removes stock)."""
    __tablename__ = "asset_exits"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_asset_exits_quantity"),
        CheckConstraint(_in("office", OFFICES), name="ck_asset_exits_office"),
        CheckConstraint(_in("exit_type", EXIT_TYPES), name="ck_asset_exits_exit_type"),
        # Business rule 3, enforced by the database as well as by the request schema.
        CheckConstraint(
            "(exit_type = 'allocation' AND assigned_to IS NOT NULL) OR "
            "(exit_type = 'consumption' AND assigned_to IS NULL)",
            name="ck_asset_exits_assigned_to",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    asset_id: int = Field(foreign_key="assets.id", index=True)
    quantity: int
    exit_type: str
    assigned_to: str | None = Field(default=None, max_length=200)
    office: str
    created_at: datetime = Field(default_factory=_now)
    user_uuid: str = Field(max_length=36)


class IncidentRecord(SQLModel, table=True):
    """One reported incident (internal, branch or customer). Mapped to the `Incident` schema in incident_models.py."""
    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint(_in("category", INCIDENT_CATEGORIES), name="ck_incidents_category"),
        CheckConstraint(_in("status", STATUSES), name="ck_incidents_status"),
        CheckConstraint(_in("origin", ORIGINS), name="ck_incidents_origin"),
        CheckConstraint(_in("branch", BRANCHES), name="ck_incidents_branch"),
    )

    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(max_length=200)
    description: str
    category: str
    status: str = Field(index=True)
    origin: str
    branch: str
    # uuid of the TinyDB user who reported it; null for imported history. Not a foreign key (users are not in Postgres).
    reported_by: str | None = Field(default=None, max_length=36)
    # timestamptz: the API always sends and reads UTC, so the browser can show local time.
    created_at: datetime = Field(default_factory=_now, sa_column=Column(DateTime(timezone=True), nullable=False, index=True))
    updated_at: datetime = Field(default_factory=_now, sa_column=Column(DateTime(timezone=True), nullable=False))


class IncidentImportSource(SQLModel, table=True):
    """Source ids (CSV ticket ids) already imported by the seed, so re-running it never duplicates.
    Never part of an incident."""
    __tablename__ = "incident_import_sources"

    source_id: str = Field(primary_key=True, max_length=60)
