# `scripts` folder

This folder contains **helper scripts** for the monorepo: development automation, maintenance utilities, repetitive tasks (setup, lint, migrations, data generation, etc.), and internal tooling.

- **Main purpose**: group support tools that do not belong to a specific app, agent, or pipeline but make the team’s work easier.
- **Recommendation**: document each script (what it does, parameters, requirements, usage examples) and keep them reproducible (and safe) across environments.

> _Spanish version: [README.es.md](./README.es.md)._

## Scripts
| Script | Purpose |
| --- | --- |
| `analyze.py` | Support-ticket (incident) CSV analysis for Customer Support. `python analyze.py incidents-COMPANY.csv` prints the report and offers to export `results.csv`. Shares its logic with `services/api`; see `services/data-analysis-utility/README.md`. Run it from a venv with `services/api/requirements.txt` installed. |
| `seed_incidents.py` | Loads the analyzer CSV into the incident manager: validates each row with the analyzer's rules, maps status/category, `description` to `title`, `date` to `created_at`, origin `customer`, branch `central` (see `services/incident-manager/BRIEFING.md`). `python seed_incidents.py [incidents.csv] [--db PATH] [--strict]`. Idempotent (keyed on `ticket_id`); invalid rows are listed by line number and rule at the end, never with an email. Reads the whole file before writing anything. Exit codes: `0` done, `1` file or database unreadable/unwritable (plain message on stderr, no traceback), `3` with `--strict` when rows were rejected. |
