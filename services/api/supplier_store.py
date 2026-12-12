"""TinyDB storage for the supplier directory.

One JSON file is the single source of truth. Access goes through this class
only, so swapping TinyDB for Postgres later means replacing this file.
"""
from __future__ import annotations

import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from tinydb import TinyDB
from tinydb.storages import MemoryStorage
from pydantic import ValidationError

from storage import open_tinydb
from supplier_models import Category, Country, Status, Supplier, SupplierIn

log = logging.getLogger("nexova.suppliers")

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "suppliers.json"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SupplierStore:
    def __init__(self, db: TinyDB, path: Optional[str] = None):
        self.path = path or "(in memory)"
        self._db = db
        self._table = db.table("suppliers")
        self._lock = threading.Lock()  # TinyDB is not thread-safe; FastAPI runs sync routes in a pool

    @classmethod
    def open(cls, path: Optional[str] = None) -> "SupplierStore":
        path = path or os.environ.get("SUPPLIERS_DB_PATH") or str(DEFAULT_DB_PATH)
        return cls(open_tinydb(path, "suppliers"), path)

    @classmethod
    def in_memory(cls) -> "SupplierStore":
        return cls(TinyDB(storage=MemoryStorage))

    def close(self) -> None:
        self._db.close()

    @staticmethod
    def _to_supplier(doc) -> Supplier:
        return Supplier(id=doc.doc_id, **doc)

    @staticmethod
    def _to_doc(s: SupplierIn, updated_at: datetime) -> dict:
        data = s.model_dump(mode="json")
        data["updated_at"] = updated_at.isoformat()
        return data

    def count(self) -> int:
        with self._lock:
            return len(self._table)

    def create(self, s: SupplierIn) -> Supplier:
        with self._lock:
            doc_id = self._table.insert(self._to_doc(s, _now()))
            return self._to_supplier(self._table.get(doc_id=doc_id))

    def get(self, supplier_id: int) -> Optional[Supplier]:
        with self._lock:
            doc = self._table.get(doc_id=supplier_id)
            return self._to_supplier(doc) if doc else None

    def list(
        self,
        *,
        country: Optional[Country] = None,
        category: Optional[Category] = None,
        status: Optional[Status] = None,
    ) -> list[Supplier]:
        with self._lock:
            docs = self._table.all()
        out = []
        for d in docs:
            if not (
                (country is None or d.get("country") == country)
                and (category is None or category in d.get("categories", []))
                and (status is None or d.get("status") == status)
            ):
                continue
            try:
                out.append(self._to_supplier(d))
            except ValidationError:
                # One damaged record must not take the whole directory down; log it for the operator.
                log.error("Skipping supplier %s: stored data no longer matches the model", d.doc_id)
        return sorted(out, key=lambda s: s.id)

    def update_rate(self, supplier_id: int, monthly_rate: float) -> Optional[Supplier]:
        """Change the rate and record when (audit trail)."""
        with self._lock:
            if not self._table.contains(doc_id=supplier_id):
                return None
            self._table.update(
                {"monthly_rate": monthly_rate, "updated_at": _now().isoformat()}, doc_ids=[supplier_id]
            )
            return self._to_supplier(self._table.get(doc_id=supplier_id))

    def update_status(self, supplier_id: int, status: Status) -> Optional[Supplier]:
        """Suspend/activate. Does not touch updated_at (that tracks rate changes only)."""
        with self._lock:
            if not self._table.contains(doc_id=supplier_id):
                return None
            self._table.update({"status": status}, doc_ids=[supplier_id])
            return self._to_supplier(self._table.get(doc_id=supplier_id))

    def delete(self, supplier_id: int) -> bool:
        """Remove a supplier. Returns False if the id does not exist."""
        with self._lock:
            if not self._table.contains(doc_id=supplier_id):
                return False
            self._table.remove(doc_ids=[supplier_id])
            return True
