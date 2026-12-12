# packages/shared

- `types/`, `index.ts`: shared TypeScript types.
- `nexova_shared/` (Python, needs `pydantic>=2`): code reused by services and scripts.
  - `incident_csv.py`: validation of a support-ticket CSV row (`validate_row`, `Rule`, `RULE_LABELS`, `check_columns`). Used by `services/api/analysis.py` (API and `scripts/analyze.py`) and by `services/api/incident_seed.py` (`scripts/seed_incidents.py`). Privacy: errors carry rule codes only, never the offending value (it may be a customer email).

Import from `services/api` or a script after `import shared_path` (adds this folder to `sys.path`).
