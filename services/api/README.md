# services/api

Backend for the incident (support-ticket) analysis. The validation and analysis logic here is the single implementation: the CLI in [`scripts/analyze.py`](../../scripts/analyze.py) and the HTTP API both use it. Business context, test data and briefing: [`../data-analysis-utility/`](../data-analysis-utility/).

The CSV contains customer emails, so it is **never sent to an external AI tool**, and no output (console, export, API response, error) ever contains an individual email.

## Files
| File | Purpose |
| --- | --- |
| `models.py` | Pydantic `Incident` model, validation rules and their labels |
| `analysis.py` | CSV reading + metrics (`AnalysisResult`). No console I/O |
| `reporting.py` | Export rows/labels shared by the CLI and the API |
| `main.py` | FastAPI app |
| `tests/` | Briefing numbers, every rule, API behaviour, no-email-in-output checks |

## Run
```bash
cd services/api
py -m venv .venv
.venv\Scripts\activate            # Windows (source .venv/bin/activate on macOS/Linux)
pip install -r requirements-dev.txt

uvicorn main:app --reload --host 127.0.0.1 --port 8000     # docs at http://127.0.0.1:8000/docs
pytest
```

## Endpoints
| Method + path | Does |
| --- | --- |
| `POST /api/incidents/analyze` | Multipart `file` (UTF-8 CSV, max 10 MB) → summary JSON. 422 for empty / unreadable / missing-columns files, 413 if too large |
| `GET /api/incidents/results/export` | Last analysis as a downloadable `results.csv`. 404 if nothing has been analysed yet |
| `POST /api/incidents/results/export` | Same CSV for a result JSON the client sends (stateless; the backoffice uses this so concurrent users never see each other's result) |
| `GET /api/health` | Liveness check |

The upload is processed in memory: never written to disk, never logged, error messages never echo file content. The server keeps only the aggregate counts of the last analysis in memory (no rows, no emails). No CORS is configured; the backoffice reaches the API through the Vite dev proxy.

## Validation rules
A row is invalid if any rule fails. A row that breaks several rules counts **once** as invalid and once in each rule it breaks, so the breakdown can add up to more than the invalid total.

Missing `client_company`, invalid/missing `category`, description under 5 characters, invalid/missing `agent_id` (`AGT-XX`), invalid/missing `customer_email`, `CLOSED` without `satisfaction_score`, score outside 1-5. Beyond the briefing's list, a malformed `ticket_id`/`date`/`status` and a duplicate `ticket_id` are also flagged; they appear in reports only when non-zero.

Email check: `something@domain.tld` (stricter than "contains @"; same result on the test file).

## Export format
One metric per row, columns `section,metric,value,percent_of_valid`, ready for the client report template. Exports named `results*.csv` are git-ignored.

When the central `services/nexova-api` from `docs/ARCHITECTURE_PROPOSAL.md` exists, `main.py` becomes its `customer_support` router and `analysis.py`/`models.py` its service layer.
