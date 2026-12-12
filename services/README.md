# `services` folder

This folder contains **all the backend services** (APIs and background workers) related to the company for the cross-functional AI Engineering project.

Each subfolder inside `services/` must correspond to **one specific service** (for example: `admin-api`, `data-processor-worker`) and include its own technical and functional documentation.

- **Main purpose**: to centralize all the backend logic, APIs, and queue consumers that support the company's use cases.
- **Recommendation**: document in this file (or in sub-READMEs) the services you add, their objective, the technology used, and how to run them.

> _Spanish version: [README.es.md](./README.es.md)._

## Services
| Folder | Purpose |
| --- | --- |
| `api/` | Incident (support-ticket) analysis API and shared validation/analysis logic. See `api/README.md`. |
| `incident-manager/` | Briefing for the centralized incident manager (no code; the API is in `api/`, the UI in `uis/web` under `/backoffice/incidents`). |
| `data-analysis-utility/` | Briefing, test data and overview for the incident analysis project (no code). |
