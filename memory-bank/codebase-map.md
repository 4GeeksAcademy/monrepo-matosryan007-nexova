# Codebase map (what exists today)

Facts below were read from the repo on 2026-12-08. Verify against the folder's `README.md` before relying on details.

## Product code
| Path | What it is | Stack | Run / check |
| --- | --- | --- | --- |
| `uis/web` (public site) | EN (`/`, `/application`) and ES (`/es`, `/es/application`). Copy in `lib/public/content.ts`, components in `components/public` and `components/forms`, SEO via `lib/public/metadata.ts`. Form validation is a typed pure module (`lib/public/talentValidation.ts`) driven by React state; the form only simulates submission. | Next.js 16 App Router, React 19, TS, Tailwind 4 | `npm run dev`, `npm run build` |
| `uis/web` (backoffice) | Internal app under `/backoffice` with its own root layout and client-side auth gate (`components/backoffice/BackofficeShell.tsx`). Tools: `/backoffice/incidents` (list + summary), `/backoffice/incidents/new` (report form), `/backoffice/support/incident-analysis`, `/backoffice/operations/suppliers`. Single API layer in `lib/backoffice/api.ts`; label tables in `lib/backoffice/types.ts`, `supplierTypes.ts`. | Next.js 16, React 19, TS, Tailwind 4 | Start the API first, then `npm run dev`; `next.config.ts` rewrites `/api`, `/auth`, `/users`, `/profiles`, `/suppliers` to FastAPI (`FASTAPI_URL`, default `http://127.0.0.1:8000`) |
| `uis/web` (tracker) | M3 candidate pipeline UI at `/tracker`; talks to the external 4Geeks API. | Next.js 16, React 19, Tailwind 4, TS | `npm run dev` (3000), `npm run lint`, `npm run build` |
| `services/api` | The only backend so far: incident analysis + supplier directory | FastAPI, Pydantic, TinyDB, pytest, uv | see below |
| `src/` | M2 TypeScript domain models and utils (`types/models.ts`, `utils/{collections,search,transformations,validations}.ts`) | TypeScript | `npm run typecheck`, `npm run build` (repo root) |
| `scripts/analyze.py` | CLI for the incident CSV; shares logic with `services/api` | Python | `python analyze.py <csv>` from a venv with `services/api/requirements.txt` |

Empty template scaffolds (README only): `agents/`, `skills/` (except the template `data-analysis` skill), `mcps/`, `data/*`, `workflows/`, `shared/`, `infra/`, `internal/`.

## `services/api` in detail
| File | Role |
| --- | --- |
| `main.py` | FastAPI app; lifespan opens the supplier DB and runs the seeder |
| `analysis.py`, `reporting.py`, `shared_path.py` | CSV analysis (no console I/O), export rows shared by CLI and API; `shared_path.py` adds `packages/shared` to `sys.path` |
| `packages/shared/nexova_shared/incident_csv.py` | CSV row validation (Pydantic `Incident`, rules, labels, required columns). The one implementation used by the analyzer API/CLI and `scripts/seed_incidents.py` |
| `incident_models.py`, `incident_store.py`, `incidents_router.py`, `incident_seed.py`, `errors.py` | Incident manager (customer/branch/internal incidents): models + lifecycle, Supabase/SQLModel store (`incident_store.py`, tables in `models.py`), routes, CSV seed transformation, 400/500 error handlers |
| `supplier_models.py`, `supplier_store.py`, `seed.py`, `suppliers_router.py` | Supplier models, TinyDB storage (the only file touching the DB), seeder, routes |
| `tests/` | Briefing numbers, every validation rule, API behaviour, no-email-in-output checks (65 tests were passing at last record) |

Run (from `services/api`): create a venv, `pip install -r requirements-dev.txt`, `uvicorn main:app --reload --host 127.0.0.1 --port 8000` (docs at `/docs`), `pytest`. `uv run seed` runs the seeder by hand and prints how many records it inserted (0 if the DB already has data).

### Endpoints
| Endpoint | Behaviour |
| --- | --- |
| `GET /api/health` | Liveness |
| `POST /api/incidents/analyze` | Multipart UTF-8 CSV, max 10 MB, returns summary JSON; 422 for empty/unreadable/missing columns, 413 too large |
| `GET /api/incidents/results/export` | Last analysis as `results.csv`; 404 if none yet |
| `POST /api/incidents/results/export` | Stateless export for a result the client sends (backoffice uses this so concurrent users don't see each other's result) |
| `POST/GET /api/incidents`, `GET /api/incidents/summary`, `GET /api/incidents/{id}`, `PATCH /api/incidents/{id}/status` | Incident manager. 400 with `{message, errors:[{field,message}]}` for bad input or a forbidden status move (`open`->`in_progress`/`discarded`, `in_progress`->`resolved`/`discarded`, the rest final); 404 unknown id; generic 500 |
| `GET /api/suppliers` | List; combinable filters `country`, `category`, `status` (invalid -> 422) |
| `GET /api/suppliers/country/{c}`, `/category/{c}` | Search; optional `?status=` |
| `GET /api/suppliers/{id}` | One supplier or 404 |
| `POST /api/suppliers` | Create (201) or 422 |
| `PATCH /api/suppliers/{id}/rate` | Updates `monthly_rate` and sets `updated_at` server-side |
| `PATCH /api/suppliers/{id}/status` | `active` or `suspended` |
| `DELETE /api/suppliers/{id}` | Removes and returns it; the briefing prefers suspending (keeps history) |

Supplier routes are served under both `/api/suppliers` and `/suppliers`. No CORS is configured; the backoffice calls the same origin and Next.js rewrites proxy to FastAPI.

### Business rules worth remembering
- **Incident CSV contains customer emails: never send it to an external AI tool; never print, log, export or echo an email** (console, export, API response, errors). The server keeps only aggregate counts of the last analysis.
- A row breaking several rules counts once as invalid and once per rule, so the breakdown can exceed the invalid total.
- Supplier validation: country `Spain|USA`; currency must match (Spain=EUR, USA=USD); status `active|suspended`; at least one valid category; `monthly_rate > 0`; clients may not send `updated_at`. Valid categories: `job_boards, ats_software, assessment_tools, training_platforms, payroll_and_hr_software, video_interview, background_check, office_and_facilities, it_and_software_licenses`.
- Seeder loads the briefing's 15 suppliers only into an empty DB. Seed renewal dates are in the past on purpose (school sample project); the backoffice highlights renewals within 60 days.
- Storage: `services/api/data/suppliers.json` (override with `SUPPLIERS_DB_PATH`). The sample file is committed deliberately.

## Tracker data model (uis/web)
API base `NEXT_PUBLIC_API_URL` (default `https://playground.4geeks.com/tracker/api/v1`) in git-ignored `.env.local`. Endpoints: `/records`, `/records/{id}`, `/records/{id}/notes`. Status: `received`, `in_progress`, `selected`, `discarded`. Stages: `pending`, `review`, `personal_interview`, `technical_interview`, `offer_presented`. Always render through `STATUS_LABELS` / `STAGE_LABELS` in `lib/types.ts`.

## Relation to the architecture proposal
`docs/ARCHITECTURE_PROPOSAL.md` targets a single modular FastAPI app in `services/nexova-api/`, which does **not exist yet**. Until then `services/api/` is the only API tree; do not create a parallel one, and treat scaffolding `services/nexova-api/` as a developer decision. Intended migration (per `services/api/README.md`): `main.py` becomes the `customer_support` router, `analysis.py`/`models.py` its service layer, and `supplier_store.py` (TinyDB) is the single file to replace when moving to a real database.

## Where new code goes
Public site, backoffice and tracker -> `uis/web`; APIs -> `services/`; product AI -> `agents/`, `skills/`, `mcps/`; developer tooling -> `.agents/` (not product). Decision guide: root `README.md`, "Where should I put this?".
