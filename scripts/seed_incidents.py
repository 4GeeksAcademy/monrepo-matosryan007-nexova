"""Load the historical support-ticket CSV into the incident manager database.

Usage:  python seed_incidents.py [incidents.csv] [--db PATH] [--strict]

Defaults: the CSV is services/data-analysis-utility/incidents.csv; the database is
INCIDENTS_DB_PATH or services/api/data/incidents.json.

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
from storage import StorageError  # noqa: E402

DEFAULT_CSV = REPO / "services" / "data-analysis-utility" / "incidents.csv"


def _fail(message: str) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("csv", nargs="?", default=str(DEFAULT_CSV), help="analyzer CSV (UTF-8)")
    parser.add_argument("--db", help="TinyDB file to write (default: INCIDENTS_DB_PATH or services/api/data/incidents.json)")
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
    try:
        store = IncidentStore.open(args.db)
    except StorageError as exc:
        return _fail(str(exc))
    try:
        report = seed_rows(rows, store)
    except OSError:
        return _fail("the database could not be written. Rows already loaded are kept; fix the problem and run again.")
    finally:
        store.close()

    print(f"Database: {store.path}")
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
