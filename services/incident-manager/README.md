# Centralized Incident Manager

Briefing: [BRIEFING.md](./BRIEFING.md) (source of truth for categories, branches, origins, lifecycle and the CSV seed mapping). It replaces agents logging incidents in the legacy helpdesk: staff register customer, branch and internal incidents directly in the backoffice.

| Part | Location |
| --- | --- |
| API (model, store, routes, error handling) | [`services/api`](../api/README.md), section "Incident manager" |
| Historical seed | [`scripts/seed_incidents.py`](../../scripts/seed_incidents.py) (reads `../data-analysis-utility/incidents.csv`) |
| UI | `/backoffice/incidents` (list + summary) and `/backoffice/incidents/new` (report form) in [`uis/web`](../../uis/web) |

Quick start: `uv run --env-file .env python ../../scripts/seed_incidents.py` from `services/api` (needs `DATABASE_URL`), then run the API and the web app as described in `services/api/README.md`.
