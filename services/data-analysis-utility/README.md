# Data Analysis Utility: Incident Report Processor

Project folder for Customer Support's incident analysis (Roberto Díaz). It holds the business material; the code lives where the monorepo expects it:

| Part | Location |
| --- | --- |
| Briefing (source of truth for fields, rules, expected values) | [BRIEFING.md](./BRIEFING.md) |
| Test data, 100 rows (**contains customer emails: sensitive**) | [incidents.csv](./incidents.csv) |
| Phase 1: analysis script | [`scripts/analyze.py`](../../scripts/analyze.py) |
| Phase 2: backend (validation/analysis logic + API) | [`services/api/`](../api/README.md) |
| Phase 2: frontend (`/support/incident-analysis`) | `/backoffice/support/incident-analysis` in [`uis/web/`](../../uis/web) |

## Quick start
```bash
# Script
cd scripts
../services/api/.venv/Scripts/python analyze.py ../services/data-analysis-utility/incidents.csv

# API + UI: see services/api/README.md and uis/web
```
Expected result on the test file: 100 records, 96 valid, 4 invalid, average satisfaction 3.84 (all asserted in `services/api/tests`).
