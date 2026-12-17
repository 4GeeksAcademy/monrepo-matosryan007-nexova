"""Seeder for the inventory (Supabase Postgres):  uv run seed-inventory

Idempotent: it only seeds an EMPTY assets table. Needs DATABASE_URL.
Exit codes: 0 done (or already seeded), 1 database problem.
The orders carry a fixed placeholder `user_uuid`, because seed data is not made by a signed-in user.
"""
from __future__ import annotations

import sys

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from database import create_db_and_tables, get_engine
from models import Asset, AssetEntry, AssetExit

SEED_USER_UUID = "00000000-0000-0000-0000-000000000000"

ASSETS = [  # (name, sku, category, office)
    ('Laptop 14" Business', "NXV-IT-001", "hardware", "Valencia"),
    ('Laptop 14" Business', "NXV-IT-002", "hardware", "Miami"),
    ("Ergonomic mouse", "NXV-PER-001", "peripherals", "Valencia"),
    ("USB-C Hub", "NXV-PER-002", "peripherals", "Miami"),
    ("A4 paper ream", "NXV-OFF-001", "office_supplies", "Valencia"),
    ("Leadership training workbook", "NXV-TRN-001", "training_materials", "Valencia"),
]
ENTRIES = [  # (sku, quantity, supplier)
    ("NXV-IT-001", 10, "TechDistrib Valencia S.L."),
    ("NXV-IT-001", 5, "TechDistrib Valencia S.L."),
    ("NXV-IT-002", 8, "Office Depot Miami"),
    ("NXV-PER-001", 25, "TechDistrib Valencia S.L."),
    ("NXV-PER-002", 12, "Office Depot Miami"),
    ("NXV-OFF-001", 40, "Papelería Central Valencia"),
    ("NXV-TRN-001", 30, "Imprenta Levante S.L."),
]
EXITS = [  # (sku, quantity, exit_type, assigned_to)
    ("NXV-IT-001", 3, "allocation", "Ana Pérez (Talent Selection)"),
    ("NXV-IT-002", 2, "allocation", "Daniel Ortiz (Customer Support)"),
    ("NXV-PER-001", 4, "allocation", "Marc Soler (Sales)"),
    ("NXV-OFF-001", 12, "consumption", None),
    ("NXV-TRN-001", 8, "consumption", None),
]


def seed_inventory(session: Session) -> bool:
    """Insert the briefing's sample data. False if assets already exist (nothing is touched)."""
    if session.exec(select(Asset)).first() is not None:
        return False
    assets = {sku: Asset(name=name, sku=sku, category=category, office=office) for name, sku, category, office in ASSETS}
    session.add_all(assets.values())
    session.flush()  # assigns the ids the orders point at
    for sku, quantity, supplier in ENTRIES:
        asset = assets[sku]
        session.add(AssetEntry(asset_id=asset.id, quantity=quantity, supplier=supplier, office=asset.office, user_uuid=SEED_USER_UUID))
    for sku, quantity, exit_type, assigned_to in EXITS:
        asset = assets[sku]
        session.add(AssetExit(asset_id=asset.id, quantity=quantity, exit_type=exit_type, assigned_to=assigned_to,
                              office=asset.office, user_uuid=SEED_USER_UUID))
    session.commit()  # one transaction: a failure leaves the tables empty, so re-running is safe
    return True


def main() -> int:
    engine = get_engine()
    if engine is None:
        print("DATABASE_URL is not set. Put your Supabase connection string in services/api/.env.", file=sys.stderr)
        return 1
    try:
        create_db_and_tables()
        with Session(engine) as session:
            seeded = seed_inventory(session)
    except SQLAlchemyError as exc:
        print(f"Cannot reach or write the inventory database ({type(exc).__name__}). Check DATABASE_URL.", file=sys.stderr)
        return 1
    print("Inventory seeded." if seeded else "Inventory already has data; nothing changed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
