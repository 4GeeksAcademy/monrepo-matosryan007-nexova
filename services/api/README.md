# services/api

Backend for the incident (support-ticket) analysis. The validation and analysis logic here is the single implementation: the CLI in [`scripts/analyze.py`](../../scripts/analyze.py) and the HTTP API both use it. Business context, test data and briefing: [`../data-analysis-utility/`](../data-analysis-utility/).

The CSV contains customer emails, so it is **never sent to an external AI tool**, and no output (console, export, API response, error) ever contains an individual email.

## Files
| File | Purpose |
| --- | --- |
| `shared_path.py` | Puts `packages/shared` on `sys.path` (import it before `nexova_shared`) |
| *(shared)* [`packages/shared/nexova_shared/incident_csv.py`](../../packages/shared/nexova_shared/incident_csv.py) | Pydantic CSV `Incident` model, validation rules and labels, required-columns check. Single implementation for the analyzer (API + CLI) and the incident seed |
| `analysis.py` | CSV reading + metrics (`AnalysisResult`). No console I/O |
| `reporting.py` | Export rows/labels shared by the CLI and the API |
| `main.py` | FastAPI app (lifespan opens the supplier DB and runs the seeder) |
| `supplier_models.py` | Pydantic supplier models and validation (country, status, categories, currency, rate) |
| `supplier_store.py` | TinyDB storage (the only file that touches the DB; replace it when migrating to Postgres) |
| `seed.py` | Seeder with the 15 suppliers from the briefing; only seeds an empty DB. Runs on startup and as `uv run seed` |
| `pyproject.toml` | Project metadata, dependencies and the `seed` command (for uv) |
| `suppliers_router.py` | `/api/suppliers` endpoints |
| `incident_models.py`, `incident_store.py`, `incidents_router.py` | Incident manager: models and lifecycle rules, Supabase Postgres storage (`incidents` table, `DATABASE_URL`), `/api/incidents` routes |
| `incident_seed.py` | CSV -> incident-manager transformation used by `scripts/seed_incidents.py` |
| `errors.py` | The API's error policy: 400 field-level errors on the incident endpoints, 422 without echoed input elsewhere, generic 500 for any unhandled exception |
| `storage.py` | `open_tinydb()` and `StorageError`: one clean failure for a corrupt or unreadable database file |
| `tests/` | Briefing numbers, every rule, API behaviour, no-email-in-output checks |

## Run
```bash
cd services/api
py -m venv .venv
.venv\Scripts\activate            # Windows (source .venv/bin/activate on macOS/Linux)
pip install -r requirements-dev.txt

uvicorn main:app --reload --host 127.0.0.1 --port 8000     # docs at http://127.0.0.1:8000/docs
pytest
```

Authentication requires environment configuration before starting the API:

```text
JWT_SECRET_KEY=<long-random-secret>
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Keep these values in the local, git-ignored `.env` used by the deployment
environment. The application has no hardcoded signing secret. Register through
`POST /users`, authenticate through `POST /auth/login`, then use the returned
Bearer token for `GET /auth/me` and other protected routes. Missing, malformed,
expired, or unverifiable tokens return `401 Unauthorized`.

### Password reset and change
| Method + path | Does |
| --- | --- |
| `POST /auth/forgot-password` `{email}` | Always 200 with the same message, whether or not the address exists. If it belongs to an active user, a single-use token (15 min, stored only as a SHA-256 hash) is emailed as `APP_BASE_URL/reset-password?token=...` |
| `POST /auth/reset-password` `{token, new_password}` | Sets the new password; 400 for an unknown, used or expired token; 422 if the password is under 8 characters |
| `POST /auth/change-password` `{current_password, new_password}` | Bearer token required; 400 (not 401) for a wrong current password. Returns a fresh `access_token` |

A password change or reset bumps the user's `token_version`; every JWT carries it, so all earlier tokens stop working (401). Signing in after a reset issues a new token.

Email goes out through [Resend](https://resend.com) (`email_service.py`, no extra dependency). Optional environment:

```text
RESEND_API_KEY=<key from the Resend dashboard>   # unset: the email is NOT sent (and, by default, not logged either; see DEV_LOG_EMAILS)
DEV_LOG_EMAILS=1                                 # local development only: with no API key, print the whole email (reset link included) to the log. Off by default: logs then hold only a masked address
EMAIL_FROM=Nexova <onboarding@resend.dev>        # default; this shared sender only delivers to the Resend account owner's address
APP_BASE_URL=http://localhost:3000               # base of the link in the email
RESET_TOKEN_EXPIRE_MINUTES=15
```

## Endpoints
| Method + path | Does |
| --- | --- |
| `POST /api/incidents/analyze` | Multipart `file` (UTF-8 CSV, max 10 MB) → summary JSON. 422 for empty / unreadable / missing-columns files, 413 if too large |
| `GET /api/incidents/results/export` | Last analysis as a downloadable `results.csv`. 404 if nothing has been analysed yet |
| `POST /api/incidents/results/export` | Same CSV for a result JSON the client sends (stateless; the backoffice uses this so concurrent users never see each other's result) |
| `GET /api/health` | Liveness check |

The upload is processed in memory: never written to disk, never logged, error messages never echo file content. The server keeps only the aggregate counts of the last analysis in memory (no rows, no emails). No CORS is configured; the backoffice reaches the API through the Vite dev proxy.

## Inventory (`/inventory`, Supabase Postgres via SQLModel)
Equipment and supplies for both offices (Sergio Molina, NXV-0201). Two databases run side by side: TinyDB keeps users and auth, Supabase keeps assets and orders. Orders store the TinyDB user's `uuid` (taken from the signed-in user, never from the request); there is no user table in Supabase.

Files: `database.py` (engine from `DATABASE_URL`, `get_db`), `models.py` (ORM), `schemas.py` (request/response, never ORM objects), `routers/inventory.py`, `inventory_seed.py`.

| Method + path | Does |
| --- | --- |
| `GET /inventory/products` | All assets with computed `current_stock` |
| `POST /inventory/products` | New asset (409 if the SKU exists; sending `current_stock` is rejected) |
| `GET /inventory/products/{id}` | One asset with stock (404 if unknown) |
| `POST /inventory/orders/inbound` | Delivery (`AssetEntry`): adds stock |
| `POST /inventory/orders/outbound` | Allocation or consumption (`AssetExit`): 400 `Insufficient stock for asset '...'` if it exceeds stock; nothing is written. `assigned_to` is required for `allocation` and must be empty for `consumption` (422) |
| `GET /inventory/orders` | `{entries, exits}`, newest first, each with its asset |

`current_stock = SUM(entries) - SUM(exits)` is computed on every read and is not a column. The database also enforces the foreign keys, `quantity > 0`, the allowed categories/offices/exit types and the `assigned_to` rule. Exits lock the asset row (`FOR UPDATE`) so two simultaneous exits cannot both pass the stock check. All routes need a Bearer token. Without `DATABASE_URL`, or if Supabase is unreachable, `/inventory` answers 503 and the rest of the API keeps working.

```bash
uvicorn main:app --reload --env-file .env             # creates the tables on startup if missing
uv run --env-file .env seed-inventory                 # 6 assets, 7 deliveries, 5 exits; only into an empty table
```

## Incident manager (`/api/incidents`)
Central register of customer, branch and internal incidents. Briefing: [`../incident-manager/BRIEFING.md`](../incident-manager/BRIEFING.md). All routes need a Bearer token. Allowed values (categories, branches, origins, statuses) are exactly the briefing's; see `incident_models.py`.

| Method + path | Does |
| --- | --- |
| `POST /api/incidents` | Create (201). Body: `title`, `description`, `category`, `origin`, `branch`, optional `status` (`open` default, or `in_progress`). `id`, `created_at`, `updated_at` are generated and rejected if sent. Invalid or missing fields give 400 |
| `GET /api/incidents` | Newest first. Optional combinable filters `status`, `origin`, `branch`, `category` (invalid value gives 400). Empty list on an empty DB |
| `GET /api/incidents/summary` | `total`, `by_status`, `by_category`, `by_origin`, `by_branch`; every allowed value is present, 0 when unused |
| `GET /api/incidents/{id}` | One incident, 404 if unknown |
| `PATCH /api/incidents/{id}/status` | Only `status`. `open` -> `in_progress` or `discarded`; `in_progress` -> `resolved` or `discarded`; `resolved` and `discarded` are final. A forbidden move gives 400 on field `status` |

Errors (policy in [`.agents/rules/error-handling.md`](../../.agents/rules/error-handling.md)): validation problems on the incident endpoints return `400 {"message": ..., "errors": [{"field", "message"}]}` in plain language. Every other route keeps `422 {"detail": [...]}` but without the submitted value (`input`) or `ctx`, so a rejected password is never echoed back. Any unhandled exception returns `500 {"message": <generic>}` and the details go only to the server log. A missing `JWT_SECRET_KEY` logs an error and answers `503` (not a misleading 401). A corrupt database file stops startup with a clear `StorageError` message and closes whatever was already opened. `GET /api/incidents/results/export` returns the signed-in user's own last analysis.

Each incident records `reported_by`, the uuid of the signed-in user (the server sets it; a client that sends it gets a 400). Incidents are stored in Supabase Postgres (tables `incidents` and `incident_import_sources`, created on startup). Seed the history with `uv run --env-file .env python ../../scripts/seed_incidents.py` (see [`scripts/README.md`](../../scripts/README.md)); `--database-url` overrides `DATABASE_URL`.

## Validation rules
A row is invalid if any rule fails. A row that breaks several rules counts **once** as invalid and once in each rule it breaks, so the breakdown can add up to more than the invalid total.

Missing `client_company`, invalid/missing `category`, description under 5 characters, invalid/missing `agent_id` (`AGT-XX`), invalid/missing `customer_email`, `CLOSED` without `satisfaction_score`, score outside 1-5. Beyond the briefing's list, a malformed `ticket_id`/`date`/`status` and a duplicate `ticket_id` are also flagged; they appear in reports only when non-zero.

Email check: `something@domain.tld` (stricter than "contains @"; same result on the test file).

## Export format
One metric per row, columns `section,metric,value,percent_of_valid`, ready for the client report template. Exports named `results*.csv` are git-ignored.

When the central `services/nexova-api` from `docs/ARCHITECTURE_PROPOSAL.md` exists, `main.py` becomes its `customer_support` router and `analysis.py` and the shared `incident_csv.py` its service layer.

## Supplier directory (Supplier Management)
Single source of truth for Nexova's external suppliers, replacing Patricia's spreadsheet. Briefing: [`../supplier-directory/BRIEFING.md`](../supplier-directory/BRIEFING.md). Storage is TinyDB (JSON file `services/api/data/suppliers.json`, override with `SUPPLIERS_DB_PATH`); no SQL yet. On startup the seeder loads the briefing's 15 suppliers if the DB is empty, so a restart never overwrites edits. It can also be run by hand: `uv run seed` (from `services/api`) prints how many records it inserted, and 0 if the DB already has data.

The same routes are served under `/api/suppliers` and `/suppliers`.

| Method + path | Does |
| --- | --- |
| `GET /api/suppliers` | All suppliers; optional, combinable filters `?country=Spain\|USA`, `?category=ats_software`, `?status=active\|suspended` (invalid values give 422) |
| `GET /api/suppliers/country/{Spain\|USA}` | Search by country (optional `?status=`) |
| `GET /api/suppliers/category/{category}` | Search by category (optional `?status=`), e.g. `ats_software` |
| `GET /api/suppliers/{id}` | One supplier, 404 if unknown |
| `POST /api/suppliers` | Create. 201, or 422 if invalid |
| `PATCH /api/suppliers/{id}/rate` | Update `monthly_rate`; sets `updated_at` to the time of the change |
| `PATCH /api/suppliers/{id}/status` | `active` / `suspended` |
| `DELETE /api/suppliers/{id}` | Remove a supplier; returns it (200), or 404. Prefer suspending, which keeps the commercial history |

Pydantic rejects with 422 before anything is stored: missing/unknown country, status outside `active|suspended`, empty or unknown categories, rate <= 0, currency not matching country (Spain=EUR, USA=USD), bad date/email, and any attempt to send `updated_at`.
