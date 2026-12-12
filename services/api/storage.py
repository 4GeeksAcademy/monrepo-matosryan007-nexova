"""Shared opening of the TinyDB JSON files, with one clear failure mode.

A corrupt or unreadable file raises `StorageError` with an operator-facing message
(no file content, no stack trace). The API logs it and refuses to start; scripts
print it and exit non-zero.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

from tinydb import TinyDB
from tinydb.storages import JSONStorage

log = logging.getLogger("nexova.storage")


class StorageError(RuntimeError):
    """A database file cannot be opened, read or written."""


def open_tinydb(path: str, label: str) -> TinyDB:
    """Open (creating if needed) a TinyDB JSON file and prove it is readable now,
    not at the first request. `label` names the database in messages ("auth", "suppliers"...)."""
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        db = TinyDB(path, storage=JSONStorage)
        db.tables()  # TinyDB reads lazily; this forces the read
    except json.JSONDecodeError:
        log.error("The %s database file is not valid JSON (corrupt or half-written): %s", label, path)
        raise StorageError(f"The {label} database file is corrupt. Restore it from a backup or move it aside.") from None
    except OSError as exc:
        log.error("Cannot open the %s database file %s: %s", label, path, exc.strerror or type(exc).__name__)
        raise StorageError(f"The {label} database file cannot be opened. Check its path and permissions.") from None
    return db
