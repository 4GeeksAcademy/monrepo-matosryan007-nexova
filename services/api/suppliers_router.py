"""Supplier directory endpoints (Supplier Management)."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from auth import get_current_user

from supplier_models import Category, Country, RateUpdate, Status, StatusUpdate, Supplier, SupplierIn
from supplier_store import SupplierStore

# Mounted twice in main.py: /api/suppliers (the API convention) and /suppliers (the course spec).
router = APIRouter(tags=["suppliers"], dependencies=[Depends(get_current_user)])


def get_store(request: Request) -> SupplierStore:
    return request.app.state.supplier_store


def _found(s: Optional[Supplier]) -> Supplier:
    if s is None:
        raise HTTPException(404, "Supplier not found.")
    return s


@router.get("", response_model=list[Supplier])
def list_suppliers(
    country: Optional[Country] = None,
    category: Optional[Category] = None,
    status: Optional[Status] = None,
    store: SupplierStore = Depends(get_store),
):
    """All suppliers. Optional filters (combinable): `country`, `category`, `status`.
    Without parameters, returns everything."""
    return store.list(country=country, category=category, status=status)


# Search endpoints. Declared before /{supplier_id} so the literal paths win.
@router.get("/country/{country}", response_model=list[Supplier])
def by_country(country: Country, status: Optional[Status] = None, store: SupplierStore = Depends(get_store)):
    return store.list(country=country, status=status)


@router.get("/category/{category}", response_model=list[Supplier])
def by_category(category: Category, status: Optional[Status] = None, store: SupplierStore = Depends(get_store)):
    """e.g. /category/ats_software?status=active answers "what active ATS tools do we have?"."""
    return store.list(category=category, status=status)


@router.get("/{supplier_id}", response_model=Supplier)
def get_supplier(supplier_id: int, store: SupplierStore = Depends(get_store)):
    return _found(store.get(supplier_id))


@router.post("", response_model=Supplier, status_code=201)
def create_supplier(supplier: SupplierIn, store: SupplierStore = Depends(get_store)):
    return store.create(supplier)


@router.patch("/{supplier_id}/rate", response_model=Supplier)
def update_rate(supplier_id: int, body: RateUpdate, store: SupplierStore = Depends(get_store)):
    """Update the monthly rate; `updated_at` is set to the time of this change."""
    return _found(store.update_rate(supplier_id, body.monthly_rate))


@router.patch("/{supplier_id}/status", response_model=Supplier)
def update_status(supplier_id: int, body: StatusUpdate, store: SupplierStore = Depends(get_store)):
    """Activate or suspend a supplier."""
    return _found(store.update_status(supplier_id, body.status))


@router.delete("/{supplier_id}", response_model=Supplier)
def delete_supplier(supplier_id: int, store: SupplierStore = Depends(get_store)):
    """Remove a supplier from the directory and return it (200), or 404.
    Prefer suspending to keep the commercial history."""
    supplier = _found(store.get(supplier_id))
    store.delete(supplier_id)
    return supplier
