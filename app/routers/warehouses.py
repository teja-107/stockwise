from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_admin
from app.models import Stock, User, Warehouse
from app.schemas.catalog import StockOut, WarehouseCreate, WarehouseOut

router = APIRouter(prefix="/warehouses", tags=["warehouses"])


@router.post("", response_model=WarehouseOut, status_code=status.HTTP_201_CREATED)
def create_warehouse(
    payload: WarehouseCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    warehouse = Warehouse(**payload.model_dump())
    db.add(warehouse)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Warehouse name already exists")
    return warehouse


@router.get("", response_model=list[WarehouseOut])
def list_warehouses(
    db: Session = Depends(get_db), _: User = Depends(get_current_user)
):
    return db.scalars(select(Warehouse).order_by(Warehouse.id)).all()


@router.get("/{warehouse_id}/stock", response_model=list[StockOut])
def warehouse_stock(
    warehouse_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    if db.get(Warehouse, warehouse_id) is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    rows = db.scalars(
        select(Stock).where(Stock.warehouse_id == warehouse_id).order_by(Stock.product_id)
    ).all()
    return [
        StockOut(product_id=r.product_id, warehouse_id=r.warehouse_id, quantity=r.quantity)
        for r in rows
    ]
