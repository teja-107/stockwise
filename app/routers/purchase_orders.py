from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.deps import get_current_user
from app.models import Product, PurchaseOrder, PurchaseOrderItem, User, Warehouse
from app.schemas.orders import PurchaseOrderCreate, PurchaseOrderOut
from app.services import inventory

router = APIRouter(prefix="/purchase-orders", tags=["purchase orders"])


def _load(db: Session, order_id: int) -> PurchaseOrder:
    order = db.scalar(
        select(PurchaseOrder)
        .where(PurchaseOrder.id == order_id)
        .options(selectinload(PurchaseOrder.items))
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    return order


@router.post("", response_model=PurchaseOrderOut, status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if db.get(Warehouse, payload.warehouse_id) is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    for item in payload.items:
        if db.get(Product, item.product_id) is None:
            raise HTTPException(
                status_code=404, detail=f"Product {item.product_id} not found"
            )
    order = PurchaseOrder(
        supplier_name=payload.supplier_name,
        warehouse_id=payload.warehouse_id,
        created_by=user.id,
        items=[PurchaseOrderItem(**i.model_dump()) for i in payload.items],
    )
    db.add(order)
    db.commit()
    return order


@router.get("", response_model=list[PurchaseOrderOut])
def list_purchase_orders(
    db: Session = Depends(get_db), _: User = Depends(get_current_user)
):
    return db.scalars(
        select(PurchaseOrder)
        .options(selectinload(PurchaseOrder.items))
        .order_by(PurchaseOrder.id.desc())
    ).all()


@router.get("/{order_id}", response_model=PurchaseOrderOut)
def get_purchase_order(
    order_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)
):
    return _load(db, order_id)


@router.post("/{order_id}/receive", response_model=PurchaseOrderOut)
def receive_purchase_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = _load(db, order_id)
    try:
        inventory.receive_purchase_order(db, order, user.id)
        db.commit()
    except inventory.InventoryError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc))
    db.refresh(order)
    return order


@router.post("/{order_id}/cancel", response_model=PurchaseOrderOut)
def cancel_purchase_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    order = _load(db, order_id)
    try:
        inventory.cancel_purchase_order(db, order)
        db.commit()
    except inventory.InventoryError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc))
    db.refresh(order)
    return order
