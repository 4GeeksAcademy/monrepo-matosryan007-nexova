# Progress and milestones

_Last updated: 2026-12-12. Update this file as step 4 of the pre-commit workflow in `AGENTS.md`._

Dates are merge dates of PRs into `main`, taken from git history. A local `main` can lag `origin/main`, so run `git fetch` before trusting `git log main`.

## Milestones, in order
| # | Milestone / feature | Branch | PR | Merged | Lives in | State |
| --- | --- | --- | --- | --- | --- | --- |
| M1 | Public website, static HTML/CSS/JS, EN + ES, talent registration form | committed straight to `main` | none | 2026-10-20 | Was `Nexova_Public_Website/` (removed, recoverable from git history) | Superseded by the React site |
| M2 | Domain models and data utilities (collections, search, transformations, validations) | `feature/domain-models` | #1 | 2026-10-28 | `src/` | Done |
| M3 | Talent Pipeline Tracker (Next.js): list, filters, search, detail, status/stage changes, notes, register/edit candidate | `feature/talent-pipeline-tracker` | #2, #3 | 2026-11-13, 2026-11-17 | `uis/web/` | Done; uses the external 4Geeks tracker API |
| Briefing | Full company briefing in root `BRIEFING.md` | on `main` | none | 2026-11-17 | `BRIEFING.md` | Done |
| Agent infra | Root `AGENTS.md`, `memory-bank/`, `.agents/rules/`, `.agents/skills/pre-commit-check/` | `feature/ai-agent-setup` | #4 | 2026-11-17 | repo root | Done |
| Public site v2 | React 19 + Vite + Tailwind 4, EN/ES, talent form; reuses legacy `validation.js` / `navigation.js` via init functions | `feature/react-public-website` | #5 | 2026-11-24 | `uis/website/` | Done; not visually verified in a browser |
| Architecture | Backend architecture proposal (modular monolith in `services/nexova-api/`) | `feature/architecture-proposal` | #6 | 2026-12-01 | `docs/ARCHITECTURE_PROPOSAL.md` | Done as a proposal; DB engine and auth scheme still open |
| Data analysis utility | Incident CSV analysis: CLI, FastAPI endpoints, backoffice page | `feature/data-analysis-utility` | #7 | 2026-12-02 | `scripts/analyze.py`, `services/api/`, `uis/backoffice/`, `services/data-analysis-utility/` | Done; reproduces briefing numbers (100 rows, 96 valid, 4 invalid, avg satisfaction 3.84); page not visually verified |
| Supplier directory (Milestone 09) | TinyDB + Pydantic API, seeder, backoffice page | `feature/supplier-directory` | #8 | 2026-12-03 | `services/api/supplier_*.py`, `suppliers_router.py`, `uis/backoffice/` | Done; page not visually verified |
| Supplier fixes | Align with the course checklist: `uv run seed`, combinable filters, routes under `/api/suppliers` and `/suppliers`, `DELETE`, client-side category check | `feature/supplier-directory-fixes` | not opened | not merged | same as above | **In progress** (commit `d9148f6`) |
| AUTH-01 authentication and route protection | TinyDB users/profiles, JWT login, password hashing, reusable current-user dependency, protected API routes | `feature/auth-01` | not opened | not merged | `services/api/` | **In progress** |
| Next.js consolidation | Public site, backoffice and tracker merged into one Next.js App Router app; Vite apps, legacy JS and `index.html` pages removed; FastAPI proxied via rewrites; root and app on TypeScript 5 | `refactor` | not opened | not merged | `uis/web/` | **Done in code**; not yet visually verified in a browser. The M2 demo page is now the `/utilities` route |
| Frontend auth + account | `/login` route, `/account/profile` (GET `/auth/me`, PUT `/profiles/me`), redirect to `/login` on sign-out or any 401 (token cleared in `lib/backoffice/api.ts`); shared `app/(portal)` root layout | `feature/frontend-auth` | not opened | not merged | `uis/web/` | Tested in Chrome against a throwaway DB; token stays in `localStorage` (cookie/middleware still deferred) |
| Password reset | `POST /auth/forgot-password`, `/auth/reset-password`, `/auth/change-password`; pages `/forgot-password`, `/reset-password`, `/change-password`; Resend email; "Forgot your password?" on login, "Change password" on the account page | `feature/password-reset` | not opened | not merged | `services/api/`, `uis/web/` | Reset token lasts 15 min. A password change/reset bumps `token_version`, retiring all older JWTs; `change-password` returns a fresh token and login after a reset issues a new one. Tested in Chrome with emails logged (not sent via real Resend); no rate limiting yet. Deploy: `render.yaml` defines `nexova-api` and `nexova-web` (steps in `uis/README.md`); the web service is not deployed yet |

| Incident manager | Central incident register replacing helpdesk logging by agents: model/lifecycle, 5 endpoints, 400/500 error handling, CSV history seed (`scripts/seed_incidents.py`), backoffice report form, list with inline status change, summary panel | `feature/incident-manager` (branched from `feature/password-reset`) | not opened | not merged | `services/api/`, `scripts/`, `uis/web/`, `services/incident-manager/`, `packages/shared/` | CSV validation moved from `services/api/models.py` to `packages/shared/nexova_shared/incident_csv.py` and reused by API, CLI and seed. 38 new tests pass; seed reproduces the briefing (96 inserted: open 27, resolved 56, discarded 13; technical_failure 49, process_error 35, client_complaint 12). Checked in Chrome on throwaway DBs (form errors, branch highlight, filters, status change, revert on failure). 33 older tests in `test_api.py`/`test_suppliers.py` fail on a clean HEAD (they call protected routes without a token). English-only UI. No pagination |

| Error handling | One policy across API, UI and scripts (`.agents/rules/error-handling.md`): sanitized 422s, 503 for missing JWT secret, `storage.open_tinydb`/`StorageError`, safe email logging (`DEV_LOG_EMAILS`), shared `lib/errors.ts` (`ApiError`, `describeError`, `readJson`), `error.tsx` boundaries + `global-error.tsx`, script exit codes and `--strict` | `feature/error-handling` (branched from `feature/incident-manager`) | not opened | not merged | `services/api/`, `scripts/`, `uis/web/`, `.agents/rules/` | Fixes the audit of 2026-12-12. 97 API tests pass; the same 33 older tests still fail (no token). Checked in Chrome: sign-up conflict ("Sign in instead") and API-down message. Boundaries verified by build/lint only. **Left open:** `services/api/data/auth.json` is tracked in git (needs `.gitignore` change + password rotation, developer decision) and `POST /users` lets anyone register as `admin` |

| Unit testing | pytest suites for Auth (all 13 endpoints) and Backoffice (suppliers + incidents), Jest for 3 frontend helper groups, `TESTING.md` | `feature/error-handling` | not opened | not merged | `services/api/tests/`, `uis/web/__tests__/`, `TESTING.md` | 133 new pytest tests + 26 Jest tests. Fixed the 33 older tests that called protected routes without a token (`conftest.sign_in`), so the whole API suite is green (`uv run pytest`: 263 passed). Tests call endpoint functions directly (logic, not HTTP serialisation). Added `jest`, `jest-environment-jsdom`, `@types/jest` |

| Inventory ORM (Milestone 5) | Equipment/supplies inventory in Supabase Postgres with SQLModel next to TinyDB: `Asset`, `AssetEntry`, `AssetExit`, computed `current_stock`, `/inventory` router, DB-level constraints, seeder `uv run --env-file .env seed-inventory`. TinyDB users got a `uuid` (new users, and existing ones on next sign-in) | `feature/orm` | not opened | not merged | `services/api/` (`database.py`, `models.py`, `schemas.py`, `routers/inventory.py`, `inventory_seed.py`) | 22 new tests (SQLite in memory), whole API suite green (285). **Not yet run against the real Supabase project.** `orm-BRIEFING.md` puts files under `services/`; they live in `services/api/` per `AGENTS.md`. Added `uuid` to TinyDB users because they only had an integer id |

| Inventory backoffice UI | `/backoffice/inventory/products` (stock with level badges, Inbound/Outbound buttons per product), `/orders/inbound` and `/orders/outbound` forms (`?asset=<id>` preselects the product), read-only `/orders` history; calls centralised in `lib/backoffice/inventoryApi.ts` on top of the shared `request()` (token, 401 → sign-out → `/login`, safe 4xx/5xx messages); `/inventory/*` rewrite to FastAPI | `feature/inventory-backoffice-ui` (branched from `feature/orm`) | not opened | not merged | `uis/web/` | Stock thresholds: 0 out, 1–5 low, 6+ in stock (`stockLevel` in `inventoryTypes.ts`). Lint, build and 34 Jest tests pass. Checked in Chrome against a throwaway SQLite DB and TinyDB files (list, preselected form, over-stock and missing-assignee errors, allocation, order history); not yet against the real Supabase project. No UI to create products yet |

| Incidents on Supabase | The incident manager's storage moved from TinyDB (`incidents.json`) to Supabase Postgres via SQLModel: `IncidentRecord` and `IncidentImportSource` tables with CHECK constraints and `timestamptz`, same `IncidentStore` methods so routes and UI are unchanged; the seed writes the incident and its source id in one transaction; `seed_incidents.py` takes `--database-url` (default `DATABASE_URL`) | `feature/incidents-supabase` (from `main`) | not opened | not merged | `services/api/` (`models.py`, `incident_store.py`), `scripts/seed_incidents.py` | 288 API tests pass (SQLite in memory; `conftest.py` now gives every test a private engine). Checked against the real Supabase in a rolled-back transaction: timestamptz, `FOR UPDATE` and CHECK work. Each new incident records `reported_by` (the signed-in TinyDB user's uuid, set by the server; null for imported history; shown nowhere in the UI yet). The local `incidents.json` was empty, so nothing needed moving. Users and suppliers are still TinyDB |

| Docker Compose | Root `docker-compose.yml` (dev, `.env`) and `docker-compose-production.yml` (`.env.production` via `--env-file`, no reload or bind mounts, API port not published, own `nexova-prod-*` network/volume) with `api` (FastAPI, uv, healthcheck, `nexova-data` volume for TinyDB), `web` (:3000) and `backoffice` (:3001) from one Node-Alpine image, on the named network `nexova-net`; production multi-stage Dockerfiles (prod deps only, non-root, 0.0.0.0, `EXPOSE`), `--reload` only in the dev stack; `uis/Dockerfile`, `services/Dockerfile`, per-Dockerfile `.dockerignore`, root `.env.example` and `infra/env.production.example` | `feature/docker-compose` (from `feature/incidents-supabase`) | not opened | not merged | repo root, `uis/`, `services/` | **Checked on Docker Desktop (2026-12-22) with dummy env values:** both compose files validate, images build (api 292 MB, web 783 MB), the dev stack runs (api healthy, `/`, `/es`, `/login` and the proxied `/api/health` return 200 on 3000/3001, UIs reach `http://api:8000`, containers run non-root, data volume writable, uvicorn reloader active). **Not yet run:** the production compose file (config validated only) and a real Supabase `DATABASE_URL`. `docker` is not on the shell PATH: Docker Desktop's `resources\bin` must be added Build context is the repo root (`@m2/*` alias and `packages/shared`). `FASTAPI_URL` is a build arg (`http://api:8000`) because Next bakes rewrites at build. Both UI containers serve the whole app; `APP_MODE` route blocking is a follow-up. TinyDB users start empty in the volume |

## Feature notes
- **Data analysis utility:** counts only, in memory; customer emails are never printed, logged or exported. 36 tests at delivery.
- **Supplier directory:** the seeder loads the 15 briefing suppliers only into an empty DB; rate updates record `updated_at`; list filters `country`/`category`/`status`. `DELETE` was added at the course checklist's request (the briefing prefers suspending). The backoffice page `/operations/suppliers` has filters, a new-supplier form, rate edit, suspend/activate and a 60-day renewal highlight. Seed renewal dates are past on purpose (school sample project). `.gitignore` is unchanged so everything stays visible in the repo. 65 tests passed at last record.
- **Public site:** replaced `Nexova_Public_Website/` at the developer's request.
- **AUTH-01:** User records now contain TinyDB `id`, email, `hassed_password`, active state, validated role and creation timestamp; registration can create the linked profile, and `/profiles/me` is owner-scoped.

- **Incident manager:** serves Sergio Molina (CTO), Roberto Díaz (Support) and Laura Mendoza (CEO): one structured record instead of email/Slack/word of mouth. The seed's ticket ids are kept only in a separate `imported_sources` table for duplicate control, never on an incident. `sla_breach` is a plain category, so an alert filter is a one-line addition later.

## What each delivered piece serves in the briefing
| Delivered | Department need |
| --- | --- |
| Public site | Marketing (Carmen Ruiz): website redesign, talent registration |
| M2 models/utilities, M3 tracker | Talent Selection (Javier Almeida): real-time candidate status, pipeline |
| Incident manager | CTO / Support / Executive: centralized incident visibility |
| Incident analysis | Customer Support (Roberto Díaz): visibility into ticket quality and satisfaction |
| Supplier directory | HR/Operations (Patricia Solís): single source of truth replacing her spreadsheet |
| Architecture proposal | Technology (Sergio Molina): centralised backend with telemetry from day one |

## Not started
- Backoffice (`/backoffice`): HR portal, dashboards and other departments (only the incident analysis and supplier tools exist).
- Central `services/nexova-api` (`services/api` is the first piece).
- Product AI: CV scoring/ranking, RAG over candidates, support chatbot, communication agent, recommendations.
- Telemetry/logging foundation.

## Next steps
1. Finish AUTH-01 verification, then open a PR for `feature/auth-01` and get it reviewed.
2. Confirm the open architecture decisions (DB engine, auth scheme) and whether to scaffold `services/nexova-api`.
3. Add more backoffice tools; decide which department dashboard ships next.
4. Stand up centralised logging, then the first AI feature: explainable CV scoring for Talent Selection (the core business line).
5. Check the website, incident page and supplier page visually in a browser.

## Open questions
- Which department's dashboard ships first in the backoffice.
- Database engine and authentication scheme for the central API.
- Whether to scaffold `services/nexova-api` now or keep growing `services/api`.
