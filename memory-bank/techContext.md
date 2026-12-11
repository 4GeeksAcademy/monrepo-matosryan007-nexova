# Tech Context

## Monorepo layout and where product code goes
One company, one repo. Each top-level folder has a single responsibility; read that folder's `README.md` before adding to it. **Never create a second frontend or API tree elsewhere.**

| Path | What goes here |
| --- | --- |
| `/uis` | All frontend projects |
| `./uis/web` | The single Next.js (App Router) frontend. Public site `/`, `/es` (Marketing: Carmen Ruiz); internal backoffice `/backoffice` (own root layout); candidate tracker `/tracker` |
| `/services` | Backend APIs and services (the template specifies a single centralised FastAPI app) |
| `/data` | Datasets, schemas, pipelines |
| `/agents`, `/skills`, `/mcps` | **Product** AI agents, skills and MCP servers that Nexova ships |
| `/.agents` | **Developer tooling** for coding agents (rules, skills). Not product code, not the same as `/agents` or `/skills` |
| `/workflows`, `/infra`, `/docs`, `/packages`, `/shared` | Automation, infrastructure, documentation, shared libraries |
| `/memory-bank` | Persistent context for coding agents (this folder) |

## Existing code and known exceptions
- `uis/web` also hosts the public site (replaced the Vite app `uis/website`, itself the successor of the Milestone 1 static site `Nexova_Public_Website/`; both recoverable from git history) and the backoffice (replaced the Vite app `uis/backoffice`). There are no Vite apps, `.html` pages or vanilla `.js` files left in the UIs. The FastAPI service stays in Python and is proxied by `next.config.ts` rewrites.
- `src/` — Milestone 2 TypeScript domain models and utils (its interactive demo is the `/utilities` route in `uis/web`, importing via the `@m2/*` alias) (`types/`, `utils/`, `milestone2_context/`). Built with `npm run typecheck` / `npm run build` at the repo root (TypeScript ^5, same as the tracker). `dist/` is build output and is git-ignored.
- `uis/web/` — renamed from `uis/talent-pipeline-tracker`; started as the Milestone 3 candidate pipeline UI and is now the one frontend app for the whole repo. New UI goes here as new routes.

## Tracker stack (uis/web)
Next.js 16.4.6, React 19.3.0, Tailwind CSS 4.3.3 (`@tailwindcss/turbopack`), TypeScript ^5 (repo-wide), ESLint ^9. Root layouts per area: `app/(en)` and `app/es` (public, `lang` per locale), `app/backoffice`, `app/tracker`; `app/globals.css` holds only the shared Tailwind theme. Scripts: `dev`, `build`, `start`, `lint`. Its own `AGENTS.md` carries a generated Next.js block that must stay untouched; read the guides in its `node_modules/next/dist/docs/` before using Next APIs, because they differ from older versions.

- API base URL from `NEXT_PUBLIC_API_URL` (default `https://playground.4geeks.com/tracker/api/v1`), configured in `.env.local` (git-ignored, never commit).
- All requests go through the shared `request()` helper in `lib/api.ts` (async, typed `ApiError`, AbortSignal support).
- Endpoints: `GET/POST /records`, `GET/PUT/PATCH /records/{id}`, `GET/POST /records/{id}/notes`, `DELETE /records/{id}/notes/{noteId}`.
- Candidate status: `received`, `in_progress`, `selected`, `discarded`. Stages: `pending`, `review`, `personal_interview`, `technical_interview`, `offer_presented`. Labels live in `lib/types.ts` (`STATUS_LABELS`, `STAGE_LABELS`).

## Architectural decisions and constraints
- **Human-readable UI:** raw API values (status/stage codes) are never shown to users; always map through the label tables.
- **Async everywhere:** every request handled asynchronously with visible loading and error states.
- **Explainable AI:** any CV scoring or ranking feature must return the reasons behind the score (briefing requirement).
- **SLA awareness:** support automation is designed against the 24h committed SLA (currently 48h average).
- **Integration reality:** Nexova runs HubSpot, legacy Zendesk, Google Workspace and a 2010s home-built ATS; new services should integrate with, not assume replacement of, these.
- **Observability:** the company has no telemetry today; new services must log centrally and expose metrics hooks from day one.
- **Secrets:** `.env*` files are never committed. `node_modules/` and `dist/` are never committed.
- **Delivery:** feature branches + pull requests into `main`; see `AGENTS.md` and `.agents/rules/`.
