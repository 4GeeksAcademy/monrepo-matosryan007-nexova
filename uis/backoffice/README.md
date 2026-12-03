# Nexova backoffice

Internal company app (separate layout from the public site). Entry view `/` is an overview of the available tools.

## Tools
| Route | Department | Purpose |
| --- | --- | --- |
| `/support/incident-analysis` | Customer Support (Roberto Díaz) | Upload the helpdesk incidents CSV (`incidents-COMPANY.csv`); see valid/invalid counts, categories, status, satisfaction and data-quality issues; download the one-metric-per-row CSV for the client report. Customer emails are never shown or exported. |
| `/operations/suppliers` | Operations / HR (Patricia Solís) | Supplier directory: filter by country, service category and status; register a supplier; update a monthly rate (the API records when); suspend or activate; contracts renewing within 60 days are highlighted. |

## Stack
Vite, React 19, TypeScript, React Router, Tailwind CSS 4.

## Run
Start the API first (see `services/api/README.md`), then:
```
cd uis/backoffice
npm install
npm run dev        # http://127.0.0.1:5174, opens automatically (proxies /api to http://127.0.0.1:8000)
npm run build      # typecheck + production build
```
Set `VITE_API_URL` (e.g. in a git-ignored `.env.local`) to call an API on another origin; leave it unset in dev to use the proxy.

## Structure
- `src/lib/api.ts` — the single typed API layer (async, `ApiError`, AbortSignal).
- `src/lib/supplierTypes.ts` — supplier types and label tables.
- `src/lib/types.ts` — API types and the label tables (raw codes are never rendered).
- `src/pages/` — `HomePage`, `IncidentAnalysisPage`, `SupplierDirectoryPage`.
- `src/components/` — `BarList`.
