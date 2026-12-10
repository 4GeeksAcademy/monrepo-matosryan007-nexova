# Knowledge Base — Nexova monorepo (for AI coding agents)

Start here. This folder is the persistent context for any agent working in this repo. It summarises; it does not replace the sources it points to.

## Read order (every session)
1. [`projectbrief.md`](./projectbrief.md) — who Nexova is, departments, owners, needs.
2. [`codebase-map.md`](./codebase-map.md) — what exists today, where it lives, how to run it, API surface.
3. [`progress.md`](./progress.md) — milestones in order (branches, PRs, dates), current state, next steps, open questions.
4. [`conventions-and-decisions.md`](./conventions-and-decisions.md) — rules, constraints, decision log, known inconsistencies.
5. [`techContext.md`](./techContext.md) — stack details and folder responsibilities.
6. [`docs/ARCHITECTURE_PROPOSAL.md`](../docs/ARCHITECTURE_PROPOSAL.md) — target backend design. Read before touching `services/`.
7. The `README.md` of the folder you will touch, plus `.agents/rules/` (see conventions file).

## Sources of truth (highest wins)
| Topic | Authoritative file | Digest in this folder |
| --- | --- | --- |
| Company, departments, needs | [`BRIEFING.md`](../BRIEFING.md) | `projectbrief.md` |
| Backend design | [`docs/ARCHITECTURE_PROPOSAL.md`](../docs/ARCHITECTURE_PROPOSAL.md) | none (read it directly) |
| How agents must work | [`AGENTS.md`](../AGENTS.md) + `.agents/rules/` | `conventions-and-decisions.md` |
| Incident analysis project | [`services/data-analysis-utility/BRIEFING.md`](../services/data-analysis-utility/BRIEFING.md) | `codebase-map.md` |
| Supplier directory project | [`services/supplier-directory/BRIEFING.md`](../services/supplier-directory/BRIEFING.md) | `codebase-map.md` |
| Domain model exercise (M2) | `src/milestone2_context/` | `progress.md` |
| Tracker app (M3) | `uis/talent-pipeline-tracker/memory-bank/` | `techContext.md` |
| Per-service / per-app usage | the folder's own `README.md` | `codebase-map.md` |

If a digest and its source disagree, the source wins; fix the digest.

## Other markdown in the repo, and whether to trust it
| File | Use |
| --- | --- |
| `README.md` (root) | Template orientation only. Parts are stale (says no root `AGENTS.md`, mentions a placeholder `CONTEXT.md`). The folder guide and "Where should I put this?" table are still valid. |
| `company-choice.md` | The developer's own notes on which departments and AI features they want to build (HR portal/agent, RAG support bot, CV scoring pipeline). Use it to prioritise, not as requirements. |
| `agents/`, `skills/`, `mcps/`, `data/*`, `packages/`, `shared/`, `infra/`, `workflows/`, `internal/` READMEs | Template folder guides (EN + `.es.md`). Folders are still empty scaffolds; read the README before adding anything. |
| `skills/data-analysis/` | Template skill (pandas cleaning script + `resources/common_metrics.md`). |
| `uis/talent-pipeline-tracker/AGENTS.md` | Generated Next.js block; never edit. |
| `uis/talent-pipeline-tracker/memory-bank/` | M3 task brief and checklist. `README.md` there is the create-next-app boilerplate. |

## Keeping this folder healthy
- Changing state (new feature, merged PR, decision)? Update `progress.md` (workflow step 4 in `AGENTS.md`); add a row to its milestones table when something is delivered or merged.
- Never put secrets, customer emails or candidate data here.
- Do not copy `BRIEFING.md` into this folder: two copies drift. Link to it.
