# `packages` folder

This folder contains **shared packages** for the monorepo: internal libraries, utilities, types, shared components, SDKs, clients, and any code reused by multiple applications, agents, or pipelines.

Each subfolder under `packages/` should represent **one versionable package** (for example `shared-types`, `ui`, `analytics-sdk`) with its own README.

- **Main purpose**: encourage reuse and consistency across all company deliverables.
- **Recommendation**: document packages as you add them—their public API and how they are consumed from `apps/`, `agents/`, and `workflows/`.

## Packages
| Folder | Purpose |
| --- | --- |
| `shared/` | TypeScript shared types (`types/`) and the Python package `nexova_shared`: `incident_csv.py` is the single CSV-row validation used by the incident analyzer (API and CLI) and the incident seed. Python consumers import `shared_path` (in `services/api`) first, which adds this folder to `sys.path`; it needs `pydantic`. |

> _Spanish version: [README.es.md](./README.es.md)._
