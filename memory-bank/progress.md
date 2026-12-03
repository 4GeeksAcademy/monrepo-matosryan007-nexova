# Progress

_Last updated: 2026-12-03. Update this file as step 4 of the pre-commit workflow in `AGENTS.md`._

## Done
- **M1 — Public website:** originally static HTML/CSS/JS in `Nexova_Public_Website/` (EN + ES, talent registration page); now replaced by the React version in `uis/website`.
- **M2 — Domain models:** `src/` TypeScript types and utils (PR #1).
- **M3 — Talent Pipeline Tracker:** `uis/talent-pipeline-tracker/` Next.js app with list, filters, search, detail view, notes and registration form against the 4Geeks tracker API (PR #3).
- **Company briefing:** full `BRIEFING.md` at repo root.
- **Agent infrastructure (this task):** `memory-bank/`, root `AGENTS.md`, `.agents/rules/`, `.agents/skills/pre-commit-check/`.

- **React public website:** `uis/website` (Vite + React 19 + Tailwind 4, EN/ES, talent form). Reuses legacy `validation.js` / `navigation.js` via init functions. Replaces `Nexova_Public_Website/` (removed). Not yet visually verified in a browser.

- **Architecture proposal draft:** `docs/ARCHITECTURE_PROPOSAL.md` (modular monolith in `services/nexova-api/`, aligned to the repo). All sections written (steps 1-9); pending developer review and the open decisions (DB engine, auth scheme).

- **Data Analysis Utility (academy plan, Phases 1-2):** CLI `scripts/analyze.py`; validation/analysis logic + FastAPI in `services/api/` (`POST /api/incidents/analyze`, `GET /api/incidents/results/export`; in-memory, counts only, customer emails never printed/logged/exported); briefing + 100-row test data in `services/data-analysis-utility/`; backoffice page `/support/incident-analysis` in `uis/backoffice/`. Reproduces the briefing numbers (36 tests). Commit 1 (CLI) is on `feature/data-analysis-utility`; the restructure, API and UI are pending commit. UI not yet checked visually in a browser.

- **Supplier Directory (Milestone 09, API only):** TinyDB + pydantic in `services/api/` (`supplier_*.py`, `suppliers_router.py`), briefing in `services/supplier-directory/`. Seeder (`seed.py`, also `uv run seed`) loads the 15 briefing suppliers on startup if the DB is empty; country and category search; rate updates record `updated_at`. Routes served at `/api/suppliers` and `/suppliers`; list filters `country`/`category`/`status`; `DELETE` added at the course checklist's request (briefing prefers suspending). 65 tests pass. Backoffice page `/operations/suppliers` (filters, new-supplier form, rate edit, suspend/activate, 60-day renewal highlight) builds clean; not yet checked visually in a browser. Sample data: the seed's renewal dates are past on purpose (school sample project); `.gitignore` left unchanged so everything stays visible in the repo.

## Not started
- `uis/backoffice`: HR portal, dashboards and other departments (only the support ticket analysis tool exists).
- Central `services/nexova-api` (the incident API in `services/api` is the first piece).
- Product AI: CV scoring/ranking, RAG over candidates, support chatbot, communication agent, recommendations.
- Telemetry/logging foundation.

## Next steps
1. Merge the agent-infrastructure PR after review.
2. Decide how to migrate or reference the M1 site in `uis/website`.
3. Add more backoffice tools; decide which department dashboard ships next.
4. Stand up `services/` with centralised logging, then the first AI feature: explainable CV scoring for Talent Selection (the core business line).

## Open questions
- Which department's dashboard ships first in the backoffice.
- Whether the tracker moves under `uis/backoffice` later.
