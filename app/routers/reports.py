from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_admin
from app.models import MovementReason, Product, Stock, StockMovement, User, Warehouse
from app.schemas.catalog import AdjustmentIn, StockOut
from app.schemas.orders import LowStockItem, MovementOut
from app.services import inventory

router = APIRouter(tags=["reports"])


@router.get("/reports/low-stock", response_model=list[LowStockItem])
def low_stock(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """Products whose total stock across all warehouses is at or below reorder level."""
    total = func.coalesce(func.sum(Stock.quantity), 0).label("total")
    rows = db.execute(
        select(Product, total)
        .outerjoin(Stock, Stock.product_id == Product.id)
        .group_by(Product.id)
        .having(func.coalesce(func.sum(Stock.quantity), 0) <= Product.reorder_level)
        .order_by(Product.id)
    ).all()
    return [
        LowStockItem(
            product_id=p.id,
            sku=p.sku,
            name=p.name,
            total_quantity=int(t),
            reorder_level=p.reorder_level,
        )
        for p, t in rows
    ]


@router.get("/stock/{product_id}", response_model=list[StockOut])
def product_stock(
    product_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)
):
    if db.get(Product, product_id) is None:
        raise HTTPException(status_code=404, detail="Product not found")
    rows = db.scalars(
        select(Stock).where(Stock.product_id == product_id).order_by(Stock.warehouse_id)
    ).all()
    return [
        StockOut(product_id=r.product_id, warehouse_id=r.warehouse_id, quantity=r.quantity)
        for r in rows
    ]


@router.get("/movements", response_model=list[MovementOut])
def list_movements(
    product_id: int | None = None,
    warehouse_id: int | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """The stock ledger, newest first."""
    stmt = select(StockMovement).order_by(StockMovement.id.desc())
    if product_id is not None:
        stmt = stmt.where(StockMovement.product_id == product_id)
    if warehouse_id is not None:
        stmt = stmt.where(StockMovement.warehouse_id == warehouse_id)
    return db.scalars(stmt.limit(limit).offset(offset)).all()


@router.post("/stock/adjust", response_model=MovementOut, status_code=201)
def adjust_stock(
    payload: AdjustmentIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    """Admin-only manual correction (e.g. after a stock count)."""
    if db.get(Product, payload.product_id) is None:
        raise HTTPException(status_code=404, detail="Product not found")
    if db.get(Warehouse, payload.warehouse_id) is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    try:
        movement = inventory.apply_movement(
            db,
            product_id=payload.product_id,
            warehouse_id=payload.warehouse_id,
            change=payload.change,
            reason=MovementReason.adjustment,
            reference_type="adjustment",
            user_id=user.id,
        )
        db.commit()
    except inventory.InventoryError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc))
    return movement
