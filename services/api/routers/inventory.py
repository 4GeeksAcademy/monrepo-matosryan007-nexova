"""Inventory endpoints (mounted at /inventory in main.py).

Stock is never written. `current_stock` is `SUM(entries) - SUM(exits)`, computed on every read,
and an exit is checked against it before anything is written.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, func, select

from auth import get_current_user
from database import get_db
from models import Asset, AssetEntry, AssetExit
from schemas import (
    AssetCreate, AssetEntryCreate, AssetEntryRead, AssetExitCreate, AssetExitRead, AssetRead, AssetSummary,
    OrdersRead,
)

router = APIRouter(prefix="/inventory", tags=["inventory"], dependencies=[Depends(get_current_user)])

Db = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[dict, Depends(get_current_user)]


def _user_uuid(current: dict) -> str:
    uuid = current.get("uuid")
    if not uuid:  # get_auth_user always fills it; this guards a broken user record
        raise HTTPException(500, "Something went wrong on our side. Please try again later.")
    return uuid


def _totals(db: Session, model) -> dict[int, int]:
    rows = db.exec(select(model.asset_id, func.sum(model.quantity)).group_by(model.asset_id)).all()
    return {asset_id: int(total) for asset_id, total in rows}


def _stock_by_asset(db: Session) -> dict[int, int]:
    entered, left = _totals(db, AssetEntry), _totals(db, AssetExit)
    return {asset_id: entered.get(asset_id, 0) - left.get(asset_id, 0) for asset_id in entered.keys() | left.keys()}


def _stock_of(db: Session, asset_id: int) -> int:
    entered = db.exec(select(func.coalesce(func.sum(AssetEntry.quantity), 0)).where(AssetEntry.asset_id == asset_id)).one()
    left = db.exec(select(func.coalesce(func.sum(AssetExit.quantity), 0)).where(AssetExit.asset_id == asset_id)).one()
    return int(entered) - int(left)


def _read(asset: Asset, stock: int) -> AssetRead:
    return AssetRead(**AssetSummary.model_validate(asset).model_dump(), current_stock=stock)


def _get_asset(db: Session, asset_id: int, *, lock: bool = False) -> Asset:
    # FOR UPDATE (Postgres) makes two exits on the same asset queue up, so both cannot pass the
    # stock check against the same number. SQLite ignores it.
    query = select(Asset).where(Asset.id == asset_id)
    asset = db.exec(query.with_for_update() if lock else query).first()
    if asset is None:
        raise HTTPException(404, f"Asset {asset_id} was not found.")
    return asset


@router.get("/products", response_model=list[AssetRead])
def list_assets(db: Db):
    stock = _stock_by_asset(db)
    assets = db.exec(select(Asset).order_by(Asset.id)).all()
    return [_read(a, stock.get(a.id, 0)) for a in assets]


@router.post("/products", response_model=AssetRead, status_code=201)
def create_asset(body: AssetCreate, db: Db):
    asset = Asset(**body.model_dump())
    db.add(asset)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, f"An asset with SKU '{body.sku}' already exists.") from None
    db.refresh(asset)
    return _read(asset, 0)


@router.get("/products/{asset_id}", response_model=AssetRead)
def get_asset(asset_id: int, db: Db):
    asset = _get_asset(db, asset_id)
    return _read(asset, _stock_of(db, asset_id))


@router.post("/orders/inbound", response_model=AssetEntryRead, status_code=201)
def register_entry(body: AssetEntryCreate, db: Db, current: CurrentUser):
    asset = _get_asset(db, body.asset_id)
    entry = AssetEntry(**body.model_dump(), user_uuid=_user_uuid(current))
    db.add(entry)
    db.commit()
    return AssetEntryRead(**_order_fields(entry), asset=AssetSummary.model_validate(asset))


@router.post("/orders/outbound", response_model=AssetExitRead, status_code=201)
def register_exit(body: AssetExitCreate, db: Db, current: CurrentUser):
    asset = _get_asset(db, body.asset_id, lock=True)
    available = _stock_of(db, asset.id)
    if body.quantity > available:  # rejected before anything is written
        db.rollback()
        raise HTTPException(
            400, f"Insufficient stock for asset '{asset.name}'. Available: {available}, requested: {body.quantity}."
        )
    exit_ = AssetExit(**body.model_dump(), user_uuid=_user_uuid(current))
    db.add(exit_)
    db.commit()  # also releases the row lock
    return AssetExitRead(**_order_fields(exit_), exit_type=exit_.exit_type, assigned_to=exit_.assigned_to,
                         asset=AssetSummary.model_validate(asset))


def _order_fields(order) -> dict:
    return {"id": order.id, "quantity": order.quantity, "office": order.office,
            "created_at": order.created_at, "user_uuid": order.user_uuid,
            **({"supplier": order.supplier} if isinstance(order, AssetEntry) else {})}


@router.get("/orders", response_model=OrdersRead)
def list_orders(db: Db):
    assets = {a.id: a for a in db.exec(select(Asset)).all()}
    entries = db.exec(select(AssetEntry).order_by(col(AssetEntry.created_at).desc(), col(AssetEntry.id).desc())).all()
    exits = db.exec(select(AssetExit).order_by(col(AssetExit.created_at).desc(), col(AssetExit.id).desc())).all()
    return OrdersRead(
        entries=[AssetEntryRead(**_order_fields(e), asset=AssetSummary.model_validate(assets[e.asset_id])) for e in entries],
        exits=[AssetExitRead(**_order_fields(x), exit_type=x.exit_type, assigned_to=x.assigned_to,
                             asset=AssetSummary.model_validate(assets[x.asset_id])) for x in exits],
    )
