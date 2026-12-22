from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.deps import get_current_user
from app.models import Product, SalesOrder, SalesOrderItem, User, Warehouse
from app.schemas.orders import SalesOrderCreate, SalesOrderOut
from app.services import inventory

router = APIRouter(prefix="/sales-orders", tags=["sales orders"])


def _load(db: Session, order_id: int) -> SalesOrder:
    order = db.scalar(
        select(SalesOrder)
        .where(SalesOrder.id == order_id)
        .options(selectinload(SalesOrder.items))
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Sales order not found")
    return order


@router.post("", response_model=SalesOrderOut, status_code=status.HTTP_201_CREATED)
def create_sales_order(
    payload: SalesOrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if db.get(Warehouse, payload.warehouse_id) is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    items = []
    for line in payload.items:
        product = db.get(Product, line.product_id)
        if product is None:
            raise HTTPException(
                status_code=404, detail=f"Product {line.product_id} not found"
            )
        # Price is snapshotted at order time so later price edits don't change it.
        items.append(
            SalesOrderItem(
                product_id=product.id, quantity=line.quantity, unit_price=product.price
            )
        )
    order = SalesOrder(
        customer_name=payload.customer_name,
        warehouse_id=payload.warehouse_id,
        created_by=user.id,
        items=items,
    )
    db.add(order)
    db.commit()
    return order


@router.get("", response_model=list[SalesOrderOut])
def list_sales_orders(
    db: Session = Depends(get_db), _: User = Depends(get_current_user)
):
    return db.scalars(
        select(SalesOrder)
        .options(selectinload(SalesOrder.items))
        .order_by(SalesOrder.id.desc())
    ).all()


@router.get("/{order_id}", response_model=SalesOrderOut)
def get_sales_order(
    order_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)
):
    return _load(db, order_id)


@router.post("/{order_id}/confirm", response_model=SalesOrderOut)
def confirm_sales_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = _load(db, order_id)
    try:
        inventory.confirm_sales_order(db, order, user.id)
        db.commit()
    except inventory.InsufficientStock as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc))
    except inventory.InventoryError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc))
    db.refresh(order)
    return order


@router.post("/{order_id}/cancel", response_model=SalesOrderOut)
def cancel_sales_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = _load(db, order_id)
    try:
        inventory.cancel_sales_order(db, order, user.id)
        db.commit()
    except inventory.InventoryError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc))
    db.refresh(order)
    return order
