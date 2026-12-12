"""HTTP API for the support-ticket analysis (Customer Support domain).

Run:  uvicorn main:app --reload --port 8000

Privacy: the uploaded CSV is processed in memory only. It is never written to
disk and never logged. Responses contain aggregate counts, never individual
rows or emails. Error messages never echo file content.
"""
from __future__ import annotations

import csv
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response

import shared_path  # noqa: F401  (puts packages/shared on sys.path)
from nexova_shared.incident_csv import MissingColumnsError
from analysis import AnalysisResult, analyze_bytes
from reporting import export_csv_text
from seed import seed_database
from supplier_store import SupplierStore
import errors
from incident_store import IncidentStore
from incidents_router import router as incidents_router
from suppliers_router import router as suppliers_router
from auth import get_current_user
from auth_router import auth_router, user_router, profile_router
from user_store import UserStore

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB; a month of tickets is ~15 KB per 100 rows

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Supplier directory: open the TinyDB file and seed it if empty, so the
    # directory is never empty on startup (path: SUPPLIERS_DB_PATH env var).
    store = SupplierStore.open()
    seed_database(store)
    app.state.supplier_store = store
    incident_store = IncidentStore.open()  # path: INCIDENTS_DB_PATH env var
    app.state.incident_store = incident_store
    user_store = UserStore.open()
    app.state.user_store = user_store
    yield
    store.close()
    incident_store.close()
    user_store.close()


app = FastAPI(
    title="Nexova API",
    version="0.2.0",
    description="Support-ticket CSV analysis, the incident manager and the supplier directory.",
    lifespan=lifespan,
)
app.include_router(suppliers_router, prefix="/api/suppliers")
app.include_router(suppliers_router, prefix="/suppliers")  # same routes, path as in the course spec
# Incident manager. It shares the /api/incidents prefix with the CSV analyzer routes below
# (/analyze, /results/export); the paths never overlap.
app.include_router(incidents_router, prefix="/api/incidents")
errors.register(app)
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(profile_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Aggregate counts of the most recent analysis (never rows or emails), kept in
# memory only so GET /api/incidents/results/export can serve it.
_last_result: AnalysisResult | None = None


def _csv_response(result: AnalysisResult) -> Response:
    return Response(
        content=export_csv_text(result),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="results.csv"'},
    )


@app.post("/api/incidents/analyze", response_model=AnalysisResult, dependencies=[Depends(get_current_user)])
async def analyze_incidents(file: Annotated[UploadFile, File(description="incidents CSV (UTF-8)")]):
    global _last_result
    # Read at most limit+1 bytes so an oversized upload is rejected without
    # loading all of it.
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "The file is too large (limit 10 MB).")
    if not data.strip():
        raise HTTPException(422, "The file is empty.")
    try:
        result = analyze_bytes(data, source_file=file.filename or "")
    except MissingColumnsError as exc:
        raise HTTPException(422, f"The CSV is missing required columns: {exc}") from None
    except (UnicodeDecodeError, csv.Error):
        raise HTTPException(422, "The file is not a readable UTF-8 CSV.") from None
    _last_result = result
    return result


@app.get("/api/incidents/results/export", dependencies=[Depends(get_current_user)])
def export_last_results() -> Response:
    """Download the most recent analysis as CSV (one metric per row)."""
    if _last_result is None:
        raise HTTPException(404, "No analysis available yet. Upload a CSV to /api/incidents/analyze first.")
    return _csv_response(_last_result)


@app.post("/api/incidents/results/export", dependencies=[Depends(get_current_user)])
def export_given_results(result: AnalysisResult) -> Response:
    """Same CSV for a result the client already holds (no server-side state;
    used by the backoffice so concurrent users never see each other's result)."""
    return _csv_response(result)
