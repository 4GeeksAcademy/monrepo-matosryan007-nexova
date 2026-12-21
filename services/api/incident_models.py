"""Pydantic models for the centralized incident manager.

Allowed values come from services/incident-manager/BRIEFING.md. Not to be
confused with models.py, which validates the *CSV rows* of the analyzer.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Category = Literal[
    "technical_failure",
    "process_error",
    "client_complaint",
    "candidate_issue",
    "staff_issue",
    "sla_breach",
    "data_quality",
    "other",
]
Status = Literal["open", "in_progress", "resolved", "discarded"]
Origin = Literal["customer", "branch", "internal"]
Branch = Literal["central", "valencia_operations", "miami_office", "remote"]

CATEGORIES: tuple[str, ...] = Category.__args__  # type: ignore[attr-defined]
STATUSES: tuple[str, ...] = Status.__args__  # type: ignore[attr-defined]
ORIGINS: tuple[str, ...] = Origin.__args__  # type: ignore[attr-defined]
BRANCHES: tuple[str, ...] = Branch.__args__  # type: ignore[attr-defined]

# Lifecycle: resolved and discarded are final (no entry here).
TRANSITIONS: dict[str, tuple[str, ...]] = {
    "open": ("in_progress", "discarded"),
    "in_progress": ("resolved", "discarded"),
}

# A new incident may start open, or already in progress if someone is handling it.
# Starting in a final state would skip the lifecycle, so it is rejected.
CreatableStatus = Literal["open", "in_progress"]


class IncidentIn(BaseModel):
    """Body for POST /api/incidents. `id`, `created_at` and `updated_at` are system-generated."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    category: Category
    origin: Origin
    branch: Branch
    status: CreatableStatus = "open"


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Status


class Incident(BaseModel):
    id: int
    title: str
    description: str
    category: Category
    status: Status
    origin: Origin
    branch: Branch
    reported_by: Optional[str] = None  # uuid of the signed-in user who reported it; set by the server, never by the client
    created_at: datetime
    updated_at: datetime


class Summary(BaseModel):
    """Aggregated metrics. Every allowed value is present, with 0 when unused, so an
    empty database yields zero metrics instead of an error."""

    total: int
    by_status: dict[str, int]
    by_category: dict[str, int]
    by_origin: dict[str, int]
    by_branch: dict[str, int]


class TransitionError(ValueError):
    """The requested status change breaks the lifecycle."""


def check_transition(current: str, new: str) -> None:
    if new not in TRANSITIONS.get(current, ()):
        if current not in TRANSITIONS:
            raise TransitionError(f"This incident is {current.replace('_', ' ')}, a final state, so its status can no longer change.")
        allowed = " or ".join(s.replace("_", " ") for s in TRANSITIONS[current])
        raise TransitionError(f"An incident that is {current.replace('_', ' ')} can only move to {allowed}.")
