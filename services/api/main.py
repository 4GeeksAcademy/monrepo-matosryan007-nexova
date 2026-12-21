"""HTTP API for the support-ticket analysis (Customer Support domain).

Run:  uvicorn main:app --reload --port 8000

Privacy: the uploaded CSV is processed in memory only. It is never written to
disk and never logged. Responses contain aggregate counts, never individual
rows or emails. Error messages never echo file content.
"""
from __future__ import annotations

import csv
import logging
from contextlib import ExitStack, asynccontextmanager, closing
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.exc import SQLAlchemyError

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
import auth
from auth import get_current_user
from auth_router import auth_router, user_router, profile_router
from user_store import UserStore
from database import create_db_and_tables
from routers.inventory import router as inventory_router

log = logging.getLogger("nexova.api")

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB; a month of tickets is ~15 KB per 100 rows


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Supplier directory: open the TinyDB file and seed it if empty, so the
    # directory is never empty on startup (path: SUPPLIERS_DB_PATH env var).
    # ExitStack closes whatever was already opened if a later store fails to open (corrupt file,
    # bad permissions): StorageError carries the clear message, and nothing is left half-open.
    if not auth.SECRET_KEY:
        log.error("JWT_SECRET_KEY is not set: the API will start, but sign-in and all protected routes will answer 503.")
    with ExitStack() as stack:
        store = stack.enter_context(closing(SupplierStore.open()))
        seed_database(store)
        app.state.supplier_store = store
        app.state.incident_store = stack.enter_context(closing(IncidentStore.open()))  # Supabase (DATABASE_URL)
        app.state.user_store = stack.enter_context(closing(UserStore.open()))
        # Inventory (Supabase Postgres). A missing or unreachable database must not stop the TinyDB
        # features from working: log the kind of failure and let /inventory answer 503.
        try:
            create_db_and_tables()
        except SQLAlchemyError as exc:
            log.error("Cannot reach the inventory database (%s): /inventory will answer 503.", type(exc).__name__)
        yield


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
app.include_router(inventory_router)  # /inventory/...


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Aggregate counts of each user's most recent analysis (never rows or emails), kept in memory only
# so GET /api/incidents/results/export can serve it. Keyed by user id so people never see each other's.
_last_results: dict[int, AnalysisResult] = {}


def _csv_response(result: AnalysisResult) -> Response:
    return Response(
        content=export_csv_text(result),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="results.csv"'},
    )


@app.post("/api/incidents/analyze", response_model=AnalysisResult)
async def analyze_incidents(
    file: Annotated[UploadFile, File(description="incidents CSV (UTF-8)")],
    current: Annotated[dict, Depends(get_current_user)],
):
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
    _last_results[current["id"]] = result
    return result


@app.get("/api/incidents/results/export")
def export_last_results(current: Annotated[dict, Depends(get_current_user)]) -> Response:
    """Download your most recent analysis as CSV (one metric per row)."""
    result = _last_results.get(current["id"])
    if result is None:
        raise HTTPException(404, "No analysis available yet. Upload a CSV to /api/incidents/analyze first.")
    return _csv_response(result)


@app.post("/api/incidents/results/export", dependencies=[Depends(get_current_user)])
def export_given_results(result: AnalysisResult) -> Response:
    """Same CSV for a result the client already holds (no server-side state;
    used by the backoffice so concurrent users never see each other's result)."""
    return _csv_response(result)
