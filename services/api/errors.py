"""One error-handling policy for the whole API (see .agents/rules/error-handling.md).

- Validation problems on the incident endpoints return 400 with
  {"message": ..., "errors": [{"field": ..., "message": ...}]} in plain language.
- Validation problems everywhere else keep FastAPI's 422 + {"detail": [...]}, but WITHOUT the
  submitted value (`input`) or its `ctx`: FastAPI echoes them by default, which would send a
  rejected password or email back to the caller (and into proxy logs).
- Any unhandled exception returns 500 with a generic message; the details go to the server log,
  never to the client.
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import http_exception_handler as default_http_handler
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

log = logging.getLogger("nexova.api")

INCIDENTS_PREFIX = "/api/incidents"
# The CSV analyzer shares the prefix and keeps its own 422 contract.
ANALYZER_PATHS = (f"{INCIDENTS_PREFIX}/analyze", f"{INCIDENTS_PREFIX}/results/export")

FIELD_NAMES = {"title": "Title", "description": "Description", "category": "Category",
               "origin": "Origin", "branch": "Branch", "status": "Status"}


def _is_manager_path(path: str) -> bool:
    return (path == INCIDENTS_PREFIX or path.startswith(INCIDENTS_PREFIX + "/")) and path not in ANALYZER_PATHS


def _plain(error: dict) -> tuple[str, str]:
    """(field, plain-language message) for one pydantic error."""
    loc = [str(p) for p in error["loc"] if p not in ("body", "query", "path")]
    field = loc[0] if loc else "request"
    label = FIELD_NAMES.get(field, field)
    kind = error["type"]
    ctx = error.get("ctx") or {}
    if kind == "missing":
        return field, f"{label} is required."
    if kind == "string_too_short":
        return field, f"{label} cannot be empty."
    if kind == "string_too_long":
        return field, f"{label} is too long (maximum {ctx.get('max_length')} characters)."
    if kind == "literal_error":
        allowed = ", ".join(str(v) for v in (ctx.get("expected") or "").replace("'", "").split(" or ") if v)
        return field, f"{label} is not an allowed value. Allowed values: {allowed}."
    if kind == "extra_forbidden":
        return field, f"{label} is set by the system and cannot be sent."
    if kind in ("int_parsing", "int_parsing_size"):
        return field, f"{label} must be a whole number."
    if kind in ("string_type", "model_attributes_type", "dict_type", "json_invalid"):
        return field, f"{label} has the wrong format." if field != "request" else "The request body is not valid JSON."
    return field, f"{label} is not valid."


def _without_input(errors) -> list[dict]:
    """pydantic errors reduced to where / what / kind: never the value that was submitted."""
    return [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in errors]


async def validation_handler(request: Request, exc: RequestValidationError):
    if not _is_manager_path(request.url.path):
        return JSONResponse(status_code=422, content={"detail": _without_input(exc.errors())})
    errors = []
    for err in exc.errors():
        field, message = _plain(err)
        errors.append({"field": field, "message": message})
    return JSONResponse(status_code=400, content={"message": "Some fields are missing or invalid.", "errors": errors})


async def http_handler(request: Request, exc: HTTPException):
    # Lets handlers raise HTTPException(detail={"message", "errors"}) and keep that body flat.
    if isinstance(exc.detail, dict) and "errors" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail, headers=exc.headers)
    return await default_http_handler(request, exc)


async def database_handler(request: Request, exc: SQLAlchemyError):
    # Expected failure of the Supabase connection (down, bad credentials, timeout): 503, never the driver's text,
    # which can contain the host name or the connection string.
    log.error("Inventory database error on %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return JSONResponse(status_code=503, content={"message": "The inventory database is unavailable. Please try again later."})


async def unhandled_handler(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"message": "Something went wrong on our side. Please try again later."})


def register(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, validation_handler)
    app.add_exception_handler(HTTPException, http_handler)
    app.add_exception_handler(SQLAlchemyError, database_handler)
    app.add_exception_handler(Exception, unhandled_handler)
