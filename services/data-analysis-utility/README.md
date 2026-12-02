# data-analysis-utility

Offline analysis of the support-ticket (incident) CSV exported from the legacy helpdesk, for Roberto Díaz (Customer Support Lead). The file contains customer emails, so it is **never sent to an external AI tool**, and no output (console, export, errors) ever contains an individual email. Business context: [BRIEFING.md](./BRIEFING.md).

## Status
Step 1 of 3: CLI script (this folder). Next: expose `analysis.analyze_file()` through the FastAPI service, then a UI in `uis/backoffice`.

## Files
| File | Purpose |
| --- | --- |
| `models.py` | Pydantic `Incident` model, the validation rules and their labels |
| `analysis.py` | CSV reading + metrics (`AnalysisResult`). No console I/O, so the API can reuse it |
| `analyze.py` | Command-line report and CSV export |
| `tests/` | Briefing numbers, every rule, and a no-email-in-output check |
| `incidents.csv` | 100-row test data (contains emails, treat as sensitive) |

## Run
```bash
py -m venv .venv
.venv\Scripts\activate            # Windows (source .venv/bin/activate on macOS/Linux)
pip install -r requirements-dev.txt

python analyze.py incidents.csv              # prints the report, then asks to export
python analyze.py incidents.csv --export -o results.csv   # export without asking
python analyze.py incidents.csv --no-export  # report only
pytest                                        # run the tests
```

## Validation rules
A row is invalid if any rule fails. A row that breaks several rules counts **once** as invalid and once in each rule it breaks, so the breakdown can add up to more than the invalid total.

Missing `client_company`, invalid/missing `category`, description under 5 characters, invalid/missing `agent_id` (`AGT-XX`), invalid/missing email, `CLOSED` without score, score outside 1-5. Beyond the briefing's list, the script also flags a malformed `ticket_id`/`date`/`status` and duplicate `ticket_id`; these lines appear in the report only when non-zero.

Email check: `something@domain.tld` (stricter than "contains @"; gives the same result on the test file).

## Export format
One metric per row, columns `section,metric,value,percent_of_valid`, ready to paste into the client report template. Default file `incident_analysis_results.csv` (git-ignored).
