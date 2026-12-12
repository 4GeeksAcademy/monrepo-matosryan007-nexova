---
scope: always-active
---

# Rule: One commit per building block

**Scope:** always active, whenever a feature branch is being finished and committed.

A feature branch never ends as one big commit. Before committing, split the work into its main building blocks and make **one commit per block**, in dependency order, so a reviewer can read the pull request commit by commit.

## How to split
1. List the changes (`git status`, `git diff --stat`) and group the files by building block. Typical blocks, in this order:
   1. **Refactor / shared code** that the feature depends on (e.g. moving logic into `packages/shared/`). Behaviour unchanged.
   2. **Data model and storage** (models, store, constraints).
   3. **Backend endpoints and error handling** (`services/`).
   4. **Scripts and seeds** (`scripts/`).
   5. **Tests** for the block they cover. Put them in the same commit as that block, not in a final "tests" commit.
   6. **Frontend** (`uis/`): types and API layer first, then components, then pages and navigation.
   7. **Docs and context**: folder `README.md` files, `memory-bank/` updates, and briefing or doc files that were moved or added.
2. Each commit must be one logical change that **builds and passes the checks for the area it touches** (see step 2 of the workflow in `AGENTS.md`). Never leave an intermediate commit red.
3. A block that is too small to stand alone (a one-line import fix) goes into the block it belongs to. Do not create empty-value commits like "fix typo" for your own work in progress.
4. Keep refactors and behaviour changes in separate commits, never mixed.

## How to commit
- Stage by path (`git add <files>`) for each block; `git add -A` and `git commit -a` are not used for a feature's final commits.
- When one file belongs to two blocks, stage only the relevant hunks (`git add -p` is interactive and not available here: use `git apply --cached` with a patch of the wanted hunks) or assign the whole file to the block that needs it first.
- Check `git status` before each commit: generated files (`__pycache__/`, `.next/`, `node_modules/`, `dist/`) and `.env*` are never staged.
- Commit messages follow the delivery workflow: imperative, with a type prefix (`feat:`, `refactor:`, `test:`, `docs:`, `fix:`), plus the attribution line the environment requires.
- Show the planned commit list (message plus files) to the developer together with `git status` and wait for confirmation, as `AGENTS.md` step 5 requires, before the first `git commit` or any `git push`.

## Example
For an incident manager feature the commits would read:
1. `refactor: move CSV row validation to packages/shared`
2. `feat: add incident model, storage and lifecycle rules`
3. `feat: add incident endpoints with field-level 400 and generic 500`
4. `feat: add historical incident seed script`
5. `feat: add incident types and API layer to the backoffice`
6. `feat: add incident report form, list and summary pages`
7. `docs: document the incident manager and update the memory bank`

## Exceptions
A genuinely tiny change (one logical edit, a few lines, one area) is a single commit. If it is unclear whether a change is tiny, split it.
