"""Load the historical support-ticket CSV into the incident manager database.

Usage:  python seed_incidents.py [incidents.csv] [--database-url URL] [--strict]

Defaults: the CSV is services/data-analysis-utility/incidents.csv; the database is the
Supabase Postgres in DATABASE_URL (load it with `uv run --env-file .env ...`).

Every row is validated with the same rules as the CSV analyzer, transformed to
the manager's model (all records get origin "customer", branch "central") and
inserted once: running it twice does not duplicate anything (the CSV ticket_id
is the identifier). Invalid rows are not inserted and are listed at the end by
line number and rule. No customer email is ever printed.

Exit codes: 0 done (rejected rows are reported but do not fail the run unless --strict),
1 the file or database could not be read or written, 3 --strict and some rows were rejected.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
# The validation and storage code lives in the API service so every entry point shares it.
sys.path.insert(0, str(REPO / "services" / "api"))

import shared_path  # noqa: F401, E402
from incident_seed import read_rows, seed_rows  # noqa: E402
from incident_store import IncidentStore  # noqa: E402
from nexova_shared.incident_csv import MissingColumnsError  # noqa: E402
from database import normalize_url, database_url  # noqa: E402
from sqlalchemy.exc import SQLAlchemyError  # noqa: E402

DEFAULT_CSV = REPO / "services" / "data-analysis-utility" / "incidents.csv"


def _fail(message: str) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("csv", nargs="?", default=str(DEFAULT_CSV), help="analyzer CSV (UTF-8)")
    parser.add_argument("--database-url", help="database to write (default: DATABASE_URL)")
    parser.add_argument("--strict", action="store_true", help="exit with code 3 if any row was rejected")
    args = parser.parse_args(argv)

    # 1. Read and parse the whole file first: nothing is written if it is unreadable.
    try:
        rows = read_rows(args.csv)
    except FileNotFoundError:
        return _fail(f"file not found: {args.csv}")
    except MissingColumnsError as exc:
        return _fail(f"the CSV is missing required columns: {exc}")
    except (UnicodeDecodeError, csv.Error):
        return _fail("the file is not a readable UTF-8 CSV. Nothing was loaded.")
    except OSError:
        return _fail(f"the file cannot be read: {args.csv}")

    # 2. Open the database and insert. Safe to re-run after a failure: loaded rows are skipped.
    url = normalize_url(args.database_url) if args.database_url else database_url()
    if not url:
        return _fail("DATABASE_URL is not set. Put your Supabase connection string in services/api/.env and run with --env-file.")
    try:
        store = IncidentStore.open(url)
    except SQLAlchemyError as exc:
        # Only the failure kind: the message of a connection error can include the host or the password.
        return _fail(f"cannot reach or prepare the database ({type(exc).__name__}). Check DATABASE_URL.")
    try:
        report = seed_rows(rows, store)
    except SQLAlchemyError as exc:
        return _fail(f"the database could not be written ({type(exc).__name__}). Rows already loaded are kept; fix the problem and run again.")
    finally:
        store.close()

    print(f"Database: {store.label}")
    print(f"Rows read ............ {report.total}")
    print(f"Inserted ............. {report.inserted}")
    print(f"Already loaded ....... {report.already_loaded}")
    print(f"Rejected (invalid) ... {len(report.rejected)}")
    if report.rejected:
        print("\nRejected rows (not inserted):")
        for line, reason in report.rejected:
            print(f"  line {line}: {reason}")
        if args.strict:
            return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
