"""Pydantic models for the supplier directory (Supplier Management).

Everything that comes in is validated here, before it can touch the database.
Rules come from services/supplier-directory/BRIEFING.md.
"""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

Country = Literal["Spain", "USA"]
Status = Literal["active", "suspended"]
Category = Literal[
    "job_boards",
    "ats_software",
    "assessment_tools",
    "training_platforms",
    "payroll_and_hr_software",
    "video_interview",
    "background_check",
    "office_and_facilities",
    "it_and_software_licenses",
]
CURRENCY_BY_COUNTRY = {"Spain": "EUR", "USA": "USD"}

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SupplierIn(BaseModel):
    """Body for creating a supplier. `updated_at` is system-generated, never accepted."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1)
    country: Country
    categories: list[Category] = Field(min_length=1)
    monthly_rate: float = Field(gt=0)
    currency: Literal["EUR", "USD"]
    status: Status
    contract_renewal_date: Optional[date] = None  # YYYY-MM-DD
    contact_email: Optional[str] = None
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _check(self) -> "SupplierIn":
        expected = CURRENCY_BY_COUNTRY[self.country]
        if self.currency != expected:
            raise ValueError(f"a supplier from {self.country} must use currency {expected}")
        if self.contact_email is not None and not _EMAIL.match(self.contact_email):
            raise ValueError("contact_email is not a valid email address")
        return self


class Supplier(SupplierIn):
    """A stored supplier: the input plus system fields."""

    id: int
    updated_at: datetime  # last rate update (or creation)


class RateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    monthly_rate: float = Field(gt=0)


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Status
