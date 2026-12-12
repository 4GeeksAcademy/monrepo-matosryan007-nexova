"""Pydantic model and validation rules for a support-ticket (incident) CSV row.

Shared package: the single implementation used by the CSV analyzer (CLI and API)
and by the incident-manager seed. Do not copy it; import `nexova_shared.incident_csv`.

Privacy: validation errors are mapped to a *rule code* only. The offending value
(which may be a customer email) is never copied into a message or log.
"""
from __future__ import annotations

from datetime import date as Date
from enum import Enum
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    ValidationInfo,
    field_validator,
)
from pydantic_core import PydanticCustomError

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

REQUIRED_COLUMNS = (
    "ticket_id", "date", "client_company", "category", "description",
    "agent_id", "status", "customer_email", "satisfaction_score",
)


class MissingColumnsError(ValueError):
    """The CSV header lacks required columns (column names are not sensitive)."""


def check_columns(fieldnames) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in (fieldnames or [])]
    if missing:
        raise MissingColumnsError(", ".join(missing))


class Category(str, Enum):
    TECHNICAL = "TECHNICAL"
    BILLING = "BILLING"
    ACCESS = "ACCESS"
    HR_QUERY = "HR_QUERY"
    COMPLAINT = "COMPLAINT"


class Status(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    DISCARDED = "DISCARDED"


class Rule(str, Enum):
    """Why a record is invalid. The first seven come from the briefing."""

    MISSING_CLIENT_COMPANY = "missing_client_company"
    INVALID_CATEGORY = "invalid_category"
    INVALID_DESCRIPTION = "invalid_description"
    INVALID_AGENT_ID = "invalid_agent_id"
    INVALID_EMAIL = "invalid_email"
    CLOSED_NO_SCORE = "closed_no_score"
    SCORE_OUT_OF_RANGE = "score_out_of_range"
    # Not in the briefing's rule list, but the field spec requires them.
    INVALID_FORMAT = "invalid_format"  # ticket_id, date or status
    DUPLICATE_TICKET_ID = "duplicate_ticket_id"


RULE_LABELS = {
    Rule.MISSING_CLIENT_COMPANY: "Missing client_company",
    Rule.INVALID_CATEGORY: "Invalid or missing category",
    Rule.INVALID_DESCRIPTION: "Empty or too short description",
    Rule.INVALID_AGENT_ID: "Invalid or missing agent_id",
    Rule.INVALID_EMAIL: "Invalid or missing email",
    Rule.CLOSED_NO_SCORE: "Closed ticket, no score",
    Rule.SCORE_OUT_OF_RANGE: "Score out of range (1-5)",
    Rule.INVALID_FORMAT: "Invalid ticket_id, date or status",
    Rule.DUPLICATE_TICKET_ID: "Duplicate ticket_id",
}

_FIELD_RULES = {
    "client_company": Rule.MISSING_CLIENT_COMPANY,
    "category": Rule.INVALID_CATEGORY,
    "description": Rule.INVALID_DESCRIPTION,
    "agent_id": Rule.INVALID_AGENT_ID,
    "customer_email": Rule.INVALID_EMAIL,
    "ticket_id": Rule.INVALID_FORMAT,
    "date": Rule.INVALID_FORMAT,
    "status": Rule.INVALID_FORMAT,
}

_SCORE_ERRORS = {
    "closed_no_score": Rule.CLOSED_NO_SCORE,
    "score_out_of_range": Rule.SCORE_OUT_OF_RANGE,
}


class Incident(BaseModel):
    # Field order matters: `status` must come before `satisfaction_score`.
    model_config = ConfigDict(str_strip_whitespace=True)

    ticket_id: str = Field(pattern=r"^NXV-\d{6}$")
    date: Date
    client_company: str = Field(min_length=1)
    category: Category
    description: str = Field(min_length=5)
    agent_id: str = Field(pattern=r"^AGT-\d{2}$")
    status: Status
    customer_email: str = Field(pattern=EMAIL_PATTERN)
    satisfaction_score: Optional[int] = None

    @field_validator("satisfaction_score", mode="before")
    @classmethod
    def _check_score(cls, value, info: ValidationInfo):
        if isinstance(value, str):
            value = value.strip()
        if value in (None, ""):
            if info.data.get("status") == Status.CLOSED:
                raise PydanticCustomError("closed_no_score", "closed ticket without score")
            return None
        try:
            score = int(value)
        except (TypeError, ValueError):
            raise PydanticCustomError("score_out_of_range", "score is not 1-5") from None
        if not 1 <= score <= 5:
            raise PydanticCustomError("score_out_of_range", "score is not 1-5")
        return score


def validate_row(row: dict) -> tuple[Optional[Incident], list[Rule]]:
    """Validate one CSV row. Returns (incident, []) or (None, broken rules)."""
    clean = {key: ("" if value is None else value) for key, value in row.items() if key}
    try:
        return Incident.model_validate(clean), []
    except ValidationError as exc:
        rules: list[Rule] = []
        for err in exc.errors(include_input=False, include_url=False):
            field = err["loc"][0] if err["loc"] else ""
            if field == "satisfaction_score":
                rule = _SCORE_ERRORS.get(err["type"], Rule.SCORE_OUT_OF_RANGE)
            else:
                rule = _FIELD_RULES.get(field, Rule.INVALID_FORMAT)
            if rule not in rules:
                rules.append(rule)
        return None, rules
