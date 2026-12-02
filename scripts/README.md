# `scripts` folder

This folder contains **helper scripts** for the monorepo: development automation, maintenance utilities, repetitive tasks (setup, lint, migrations, data generation, etc.), and internal tooling.

- **Main purpose**: group support tools that do not belong to a specific app, agent, or pipeline but make the team’s work easier.
- **Recommendation**: document each script (what it does, parameters, requirements, usage examples) and keep them reproducible (and safe) across environments.

> _Spanish version: [README.es.md](./README.es.md)._

## Scripts
| Script | Purpose |
| --- | --- |
| `analyze.py` | Support-ticket (incident) CSV analysis for Customer Support. `python analyze.py incidents-COMPANY.csv` prints the report and offers to export `results.csv`. Shares its logic with `services/api`; see `services/data-analysis-utility/README.md`. Run it from a venv with `services/api/requirements.txt` installed. |
