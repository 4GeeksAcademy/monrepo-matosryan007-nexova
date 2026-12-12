"""Seeder: loads Patricia's current directory (services/supplier-directory/BRIEFING.md).

Runs on API startup and as a command:  uv run seed   (or: python seed.py)
Idempotent: it only seeds an EMPTY database, so it never creates duplicates and
never overwrites rates or statuses that were edited through the API.
Every record goes through the same pydantic validation as API input.
"""
from __future__ import annotations

import sys

from pydantic import ValidationError

from storage import StorageError
from supplier_models import SupplierIn
from supplier_store import SupplierStore

SUPPLIERS_SEED = [
    {
        "name": "LinkedIn Talent Solutions",
        "country": "Spain",
        "categories": ["job_boards"],
        "monthly_rate": 1200.0,
        "currency": "EUR",
        "status": "active",
        "contract_renewal_date": "2025-03-31",
        "contact_email": "account@linkedin.com",
        "notes": "Corporate license for job posting and candidate search."
    },
    {
        "name": "InfoJobs Premium",
        "country": "Spain",
        "categories": ["job_boards"],
        "monthly_rate": 490.0,
        "currency": "EUR",
        "status": "active",
        "contract_renewal_date": "2025-06-30",
        "contact_email": "empresas@infojobs.net"
    },
    {
        "name": "Indeed Sponsored",
        "country": "USA",
        "categories": ["job_boards"],
        "monthly_rate": 850.0,
        "currency": "USD",
        "status": "active",
        "contact_email": "sales@indeed.com",
        "notes": "Pay-per-click campaigns for customer support profiles in Miami."
    },
    {
        "name": "Workable",
        "country": "Spain",
        "categories": ["ats_software"],
        "monthly_rate": 299.0,
        "currency": "EUR",
        "status": "active",
        "contract_renewal_date": "2025-09-15",
        "contact_email": "support@workable.com",
        "notes": "Primary ATS for the Valencia selection team."
    },
    {
        "name": "Greenhouse",
        "country": "USA",
        "categories": ["ats_software"],
        "monthly_rate": 620.0,
        "currency": "USD",
        "status": "suspended",
        "contact_email": "accounts@greenhouse.io",
        "notes": "Suspended after non-renewal. Sergio is evaluating migrating everything to Workable."
    },
    {
        "name": "Thomas International",
        "country": "Spain",
        "categories": ["assessment_tools"],
        "monthly_rate": 380.0,
        "currency": "EUR",
        "status": "active",
        "contract_renewal_date": "2025-12-01",
        "contact_email": "clientes@thomas.es",
        "notes": "Personality and aptitude tests for middle-management hiring processes."
    },
    {
        "name": "HireVue",
        "country": "USA",
        "categories": ["video_interview"],
        "monthly_rate": 540.0,
        "currency": "USD",
        "status": "active",
        "contract_renewal_date": "2025-08-31",
        "contact_email": "support@hirevue.com"
    },
    {
        "name": "Udemy Business",
        "country": "Spain",
        "categories": ["training_platforms"],
        "monthly_rate": 420.0,
        "currency": "EUR",
        "status": "active",
        "contract_renewal_date": "2026-01-15",
        "contact_email": "business@udemy.com",
        "notes": "Licenses for the internal team. Managed by Elena Vargas."
    },
    {
        "name": "Coursera for Teams",
        "country": "USA",
        "categories": ["training_platforms"],
        "monthly_rate": 399.0,
        "currency": "USD",
        "status": "suspended",
        "contact_email": "teams@coursera.com",
        "notes": "Suspended due to low usage. Review before Q4."
    },
    {
        "name": "Sage HR",
        "country": "Spain",
        "categories": ["payroll_and_hr_software"],
        "monthly_rate": 310.0,
        "currency": "EUR",
        "status": "active",
        "contract_renewal_date": "2025-10-01",
        "contact_email": "soporte@sage.com",
        "notes": "Payroll and personnel management software for the Valencia headquarters."
    },
    {
        "name": "Gusto",
        "country": "USA",
        "categories": ["payroll_and_hr_software"],
        "monthly_rate": 280.0,
        "currency": "USD",
        "status": "active",
        "contact_email": "support@gusto.com",
        "notes": "Payroll management for Miami office employees."
    },
    {
        "name": "Checkr",
        "country": "USA",
        "categories": ["background_check"],
        "monthly_rate": 195.0,
        "currency": "USD",
        "status": "active",
        "contract_renewal_date": "2025-11-30",
        "contact_email": "sales@checkr.com"
    },
    {
        "name": "Microsoft 365 Business",
        "country": "Spain",
        "categories": ["it_and_software_licenses"],
        "monthly_rate": 760.0,
        "currency": "EUR",
        "status": "active",
        "contact_email": "enterprise@microsoft.com",
        "notes": "Licenses for the entire Valencia and Miami workforce."
    },
    {
        "name": "Regus Valencia",
        "country": "Spain",
        "categories": ["office_and_facilities"],
        "monthly_rate": 2400.0,
        "currency": "EUR",
        "status": "active",
        "contract_renewal_date": "2025-07-01",
        "contact_email": "valencia@regus.com",
        "notes": "Lease for the main Valencia office. Includes meeting room."
    },
    {
        "name": "WeWork Miami",
        "country": "USA",
        "categories": ["office_and_facilities"],
        "monthly_rate": 3100.0,
        "currency": "USD",
        "status": "active",
        "contract_renewal_date": "2025-09-30",
        "contact_email": "miami@wework.com"
    }
]


def seed_database(store: SupplierStore) -> int:
    """Load SUPPLIERS_SEED if the database is empty. Returns how many were inserted."""
    if store.count() > 0:
        return 0
    suppliers = [SupplierIn(**s) for s in SUPPLIERS_SEED]  # validate all first: all or nothing
    for s in suppliers:
        store.create(s)
    return len(suppliers)


def main() -> None:
    """Command-line entry point (`uv run seed`): seed the configured database and report."""
    try:
        store = SupplierStore.open()
    except StorageError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from None
    try:
        inserted = seed_database(store)
        total = store.count()
    except ValidationError:
        print("Error: the built-in supplier seed data failed validation; nothing was inserted.", file=sys.stderr)
        raise SystemExit(1) from None
    except OSError:
        print("Error: could not write to the suppliers database. Check the path and permissions.", file=sys.stderr)
        raise SystemExit(1) from None
    finally:
        store.close()
    if inserted:
        print(f"Seeded {inserted} suppliers into {store.path}")
    else:
        print(f"Inserted 0 suppliers: the database already has {total} ({store.path})")


if __name__ == "__main__":
    main()
