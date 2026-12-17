"""Request and response schemas of the inventory API (Pydantic only, never ORM objects)."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Category = Literal["hardware", "peripherals", "office_supplies", "training_materials"]
Office = Literal["Valencia", "Miami"]
ExitType = Literal["allocation", "consumption"]


class _Request(BaseModel):
    # Stock, ids, dates and the user are set by the system: a request that sends them is rejected.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AssetCreate(_Request):
    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(min_length=1, max_length=40)
    category: Category
    office: Office


class AssetEntryCreate(_Request):
    asset_id: int
    quantity: int = Field(gt=0)
    supplier: str = Field(min_length=1, max_length=200)
    office: Office


class AssetExitCreate(_Request):
    asset_id: int
    quantity: int = Field(gt=0)
    exit_type: ExitType
    assigned_to: str | None = Field(default=None, max_length=200)
    office: Office

    @model_validator(mode="after")
    def _check_assigned_to(self) -> Self:
        if self.assigned_to is not None and not self.assigned_to:
            self.assigned_to = None  # blank counts as missing
        if self.exit_type == "allocation" and self.assigned_to is None:
            raise ValueError("assigned_to is required when exit_type is 'allocation'.")
        if self.exit_type == "consumption" and self.assigned_to is not None:
            raise ValueError("assigned_to must be empty when exit_type is 'consumption'.")
        return self


class _Response(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AssetSummary(_Response):
    id: int
    name: str
    sku: str
    category: Category
    office: Office


class AssetRead(AssetSummary):
    current_stock: int  # computed: sum of entries minus sum of exits, never stored


class AssetEntryRead(_Response):
    id: int
    asset: AssetSummary
    quantity: int
    supplier: str
    office: Office
    created_at: datetime
    user_uuid: str


class AssetExitRead(_Response):
    id: int
    asset: AssetSummary
    quantity: int
    exit_type: ExitType
    assigned_to: str | None
    office: Office
    created_at: datetime
    user_uuid: str


class OrdersRead(BaseModel):
    entries: list[AssetEntryRead]
    exits: list[AssetExitRead]
