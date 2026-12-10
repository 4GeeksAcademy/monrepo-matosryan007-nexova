# Conventions, decisions and known inconsistencies

## Delivery rules (from `AGENTS.md` and `.agents/rules/`)
- Work on a `feature/<short-name>` branch; never commit or push to `main`; reach `main` only through a reviewed PR.
- Before every commit, in order: re-read context -> run checks for the touched area -> verify acceptance criteria (`.agents/skills/pre-commit-check/SKILL.md`) -> update `memory-bank/progress.md` if state changed -> show `git status` and the diff, then **wait for explicit developer confirmation** before `git commit` or `git push`.
- Checks: root `src/` -> `npm run typecheck` and `npm run build`; `uis/talent-pipeline-tracker` -> `npm run lint` and `npm run build` there. Fix failures; never commit red. (Other apps: run their `npm run build`; `services/api`: `pytest`.)
- Commit messages: imperative, one logical change each (`feat: ...`, `docs: ...`, `chore: ...`).
- Never modify without explicit confirmation: `BRIEFING.md`, `.gitignore`, any `.env*`, the generated block in `uis/talent-pipeline-tracker/AGENTS.md`, lockfiles (except a deliberate dependency change), `dist/`, `node_modules/`.
- Never stage `.env*`, `node_modules/` or `dist/`.
- New feature? Load `.agents/rules/briefing-alignment.md`: name the department, quote the "What they need" item it delivers, and stop and ask if none matches.

## Rules by scope
| Rule file | Scope | Gist |
| --- | --- | --- |
| `delivery-workflow.md` | always | branches, 5-step workflow, PRs, product code only in `uis/website`, `uis/backoffice`, `services/` |
| `briefing-alignment.md` | agent-requested | tie features to a department need; respect AI constraints |
| `ui-conventions.md` | `uis/**` | human labels only, async with loading/error states, one typed API helper per app, separate public/internal layouts, document each app |

## Engineering constraints
- **Explainable AI:** every CV score or ranking returns its reasons.
- **SLA:** support automation is measured against the 24h commitment (48h average today) and the 40% first-line resolution goal.
- **Privacy:** candidate, employee and customer data is personal data. Customer emails never go to external AI tools or into logs/exports.
- **Observability from day one:** central logging and metrics hooks in anything new.
- **Integrate, don't replace:** HubSpot, legacy Zendesk, Google Workspace, 2010s ATS.
- **Async everywhere in UIs** with visible loading and error states and `AbortSignal` for search-as-you-type.
- **Course scope:** introduce only technologies covered in the course.
- **Vocabulary:** candidate, vacancy/search, consultant, client company, placement, CV scoring, ranking, pipeline status and stage, enrolment, ticket, SLA, knowledge base.

## Decision log
| Decision | Why | Where |
| --- | --- | --- |
| Single FastAPI modular monolith, not microservices | Small team, shared data, no telemetry yet | `docs/ARCHITECTURE_PROPOSAL.md` |
| Domains = departments; cross-domain calls through services only | Ownership and later extraction | `docs/ARCHITECTURE_PROPOSAL.md` |
| Everything external or AI behind adapters | Legacy tools incomplete or replaceable; AI can change without touching endpoints | `docs/ARCHITECTURE_PROPOSAL.md` |
| Tracker stays in `uis/talent-pipeline-tracker` | Predates the folder convention | `techContext.md` |
| `Nexova_Public_Website/` removed in favour of `uis/website` | Developer request; recoverable from git history | `progress.md` |
| Backend lives in `services/api/` for now | `services/nexova-api/` was proposed but never scaffolded; `services/api/README.md` says `main.py` would become the `customer_support` router | `docs/ARCHITECTURE_PROPOSAL.md` |
| TinyDB for suppliers | Milestone 09 is "lightweight storage"; `supplier_store.py` isolates it for a later Postgres move | `codebase-map.md` |
| `DELETE /suppliers/{id}` added although suspending is preferred | Course checklist asked for it | `codebase-map.md` |
| `.gitignore` left unchanged; sample supplier data and `results*.csv` handling as documented | Keeps sample data visible in the repo (school project) | `progress.md` |
| Exports named `results*.csv` are git-ignored | Output may derive from sensitive CSVs | `services/api/README.md` |

## Known inconsistencies (flag, don't silently "fix")
1. **Sales manager name.** `BRIEFING.md` says Megan Clarke in the company overview but Marcos Ibáñez in the department section. The memory-bank and architecture proposal use **Marcos Ibáñez**. `BRIEFING.md` is protected: ask the developer before editing it.
2. **Local `main` can lag `origin/main`** (it did on 2026-12-08, missing PRs #7 and #8). Fetch before comparing branches.
3. **Root `README.md` is template text** and partly stale (see `README.md` in this folder).
4. **`uis/website/dist/` is untracked** in the working tree; `dist/` must not be committed.
5. **Misspelled file names** in `src/milestone2_context/` (`BREIFING.md`, `CEHECK_YOURSELF.md`). Likely copied from the course material; don't rename without asking.
6. **Two `memory-bank` folders exist**: this one (repo-wide, agents read it) and `uis/talent-pipeline-tracker/memory-bank/` (M3 task brief and checklist, not agent context).
7. **Visual verification gap:** the website, the incident page and the supplier page build cleanly but have not been checked in a browser.

## Open questions for the developer
- Which department dashboard ships first in the backoffice (HR portal is the developer's stated interest; see `company-choice.md`).
- Database engine and authentication scheme for the central API.
- Whether to scaffold `services/nexova-api` now or keep growing `services/api`.
- Whether the tracker moves under `uis/backoffice`.
- Which Sales manager name is correct in `BRIEFING.md`.
