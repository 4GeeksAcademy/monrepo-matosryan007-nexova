"""Incident manager endpoints (mounted at /api/incidents in main.py).

The CSV analyzer lives under the same prefix (/analyze, /results/export) and is
defined in main.py; the routes below never collide with it.
"""
from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from auth import get_current_user
from incident_models import (
    Branch, Category, Incident, IncidentIn, Origin, Status, StatusUpdate, Summary, TransitionError,
)
from incident_store import IncidentStore

router = APIRouter(tags=["incidents"], dependencies=[Depends(get_current_user)])


def get_store(request: Request) -> IncidentStore:
    return request.app.state.incident_store


@router.post("", response_model=Incident, status_code=201)
def create_incident(body: IncidentIn, current: Annotated[dict, Depends(get_current_user)], store: IncidentStore = Depends(get_store)):
    """Register an incident, recording the signed-in user as its reporter. Missing or invalid fields give 400 naming the field."""
    return store.create(body, reported_by=current.get("uuid"))


@router.get("", response_model=list[Incident])
def list_incidents(
    status: Optional[Status] = None,
    origin: Optional[Origin] = None,
    branch: Optional[Branch] = None,
    category: Optional[Category] = None,
    store: IncidentStore = Depends(get_store),
):
    """Incidents, newest first. Optional combinable filters: status, origin, branch, category."""
    return store.list(status=status, origin=origin, branch=branch, category=category)


# Declared before /{incident_id} so the literal path wins.
@router.get("/summary", response_model=Summary)
def incident_summary(store: IncidentStore = Depends(get_store)):
    """Totals by status, category, origin and branch (all zero on an empty database)."""
    return store.summary()


@router.get("/{incident_id}", response_model=Incident)
def get_incident(incident_id: int, store: IncidentStore = Depends(get_store)):
    incident = store.get(incident_id)
    if incident is None:
        raise HTTPException(404, "Incident not found.")
    return incident


@router.patch("/{incident_id}/status", response_model=Incident)
def update_incident_status(incident_id: int, body: StatusUpdate, store: IncidentStore = Depends(get_store)):
    """Change only the status. open -> in_progress | discarded; in_progress -> resolved | discarded."""
    try:
        incident = store.update_status(incident_id, body.status)
    except TransitionError as exc:
        raise _bad_request("status", str(exc)) from None
    if incident is None:
        raise HTTPException(404, "Incident not found.")
    return incident


def _bad_request(field: str, message: str) -> HTTPException:
    return HTTPException(400, detail={"message": message, "errors": [{"field": field, "message": message}]})
