"""Load the historical support-ticket CSV into the incident manager database.

Usage:  python seed_incidents.py [incidents.csv] [--db PATH]

Defaults: the CSV is services/data-analysis-utility/incidents.csv; the database is
INCIDENTS_DB_PATH or services/api/data/incidents.json.

Every row is validated with the same rules as the CSV analyzer, transformed to
the manager's model (all records get origin "customer", branch "central") and
inserted once: running it twice does not duplicate anything (the CSV ticket_id
is the identifier). Invalid rows are not inserted and are listed at the end by
line number and rule. No customer email is ever printed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
# The validation and storage code lives in the API service so every entry point shares it.
sys.path.insert(0, str(REPO / "services" / "api"))

import shared_path  # noqa: F401, E402
from incident_seed import seed_file  # noqa: E402
from incident_store import IncidentStore  # noqa: E402
from nexova_shared.incident_csv import MissingColumnsError  # noqa: E402

DEFAULT_CSV = REPO / "services" / "data-analysis-utility" / "incidents.csv"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("csv", nargs="?", default=str(DEFAULT_CSV), help="analyzer CSV (UTF-8)")
    parser.add_argument("--db", help="TinyDB file to write (default: INCIDENTS_DB_PATH or services/api/data/incidents.json)")
    args = parser.parse_args(argv)

    if not Path(args.csv).is_file():
        print(f"File not found: {args.csv}", file=sys.stderr)
        return 1
    store = IncidentStore.open(args.db)
    try:
        report = seed_file(args.csv, store)
    except MissingColumnsError as exc:
        print(f"The CSV is missing required columns: {exc}", file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print("The file is not a readable UTF-8 CSV.", file=sys.stderr)
        return 1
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
