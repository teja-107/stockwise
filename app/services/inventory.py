"""Transactional stock logic.

Rules this module enforces:
  * Stock never goes negative. Removals use a conditional UPDATE
    (``... WHERE quantity >= :n``) so two concurrent orders cannot both take
    the last units; the loser sees rowcount == 0 and fails cleanly.
  * Every change to the ``stock`` summary table writes a ledger row
    (``stock_movements``) in the same transaction.
  * Order status transitions are also conditional UPDATEs, so an order cannot
    be received/confirmed twice by concurrent requests.

Functions here never commit. The caller owns the transaction, so a failure
anywhere rolls back the status change, stock changes and ledger rows together.
"""

from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    MovementReason,
    POStatus,
    PurchaseOrder,
    SalesOrder,
    SOStatus,
    Stock,
    StockMovement,
)


class InventoryError(Exception):
    """Base class for business-rule failures (mapped to HTTP 4xx by routers)."""


class InsufficientStock(InventoryError):
    def __init__(self, product_id: int, warehouse_id: int, requested: int):
        self.product_id = product_id
        self.warehouse_id = warehouse_id
        self.requested = requested
        super().__init__(
            f"Insufficient stock for product {product_id} in warehouse "
            f"{warehouse_id} (requested {requested})"
        )


class InvalidTransition(InventoryError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def apply_movement(
    db: Session,
    *,
    product_id: int,
    warehouse_id: int,
    change: int,
    reason: MovementReason,
    reference_type: str | None = None,
    reference_id: int | None = None,
    user_id: int | None = None,
) -> StockMovement:
    """Change stock by ``change`` units and record it in the ledger."""
    if change == 0:
        raise InventoryError("Stock change must be non-zero")

    stock_match = (
        Stock.product_id == product_id,
        Stock.warehouse_id == warehouse_id,
    )

    if change < 0:
        result = db.execute(
            update(Stock)
            .where(*stock_match, Stock.quantity >= -change)
            .values(quantity=Stock.quantity + change)
        )
        if result.rowcount == 0:
            raise InsufficientStock(product_id, warehouse_id, -change)
    else:
        result = db.execute(
            update(Stock).where(*stock_match).values(quantity=Stock.quantity + change)
        )
        if result.rowcount == 0:
            # No row yet for this product/warehouse: create it. If a concurrent
            # request created it first, the unique constraint fires and we
            # fall back to a plain increment.
            try:
                with db.begin_nested():
                    db.add(
                        Stock(
                            product_id=product_id,
                            warehouse_id=warehouse_id,
                            quantity=change,
                        )
                    )
            except IntegrityError:
                db.execute(
                    update(Stock)
                    .where(*stock_match)
                    .values(quantity=Stock.quantity + change)
                )

    movement = StockMovement(
        product_id=product_id,
        warehouse_id=warehouse_id,
        change=change,
        reason=reason,
        reference_type=reference_type,
        reference_id=reference_id,
        user_id=user_id,
    )
    db.add(movement)
    return movement


def receive_purchase_order(db: Session, order: PurchaseOrder, user_id: int) -> None:
    """draft -> received, adding every line to stock."""
    result = db.execute(
        update(PurchaseOrder)
        .where(PurchaseOrder.id == order.id, PurchaseOrder.status == POStatus.draft)
        .values(status=POStatus.received, received_at=_now())
    )
    if result.rowcount == 0:
        raise InvalidTransition(
            f"Purchase order {order.id} is not in draft status and cannot be received"
        )
    for item in order.items:
        apply_movement(
            db,
            product_id=item.product_id,
            warehouse_id=order.warehouse_id,
            change=item.quantity,
            reason=MovementReason.purchase_receipt,
            reference_type="purchase_order",
            reference_id=order.id,
            user_id=user_id,
        )


def cancel_purchase_order(db: Session, order: PurchaseOrder) -> None:
    """Only draft purchase orders can be cancelled (no stock has moved yet)."""
    result = db.execute(
        update(PurchaseOrder)
        .where(PurchaseOrder.id == order.id, PurchaseOrder.status == POStatus.draft)
        .values(status=POStatus.cancelled)
    )
    if result.rowcount == 0:
        raise InvalidTransition(
            f"Purchase order {order.id} is not in draft status and cannot be cancelled"
        )


def confirm_sales_order(db: Session, order: SalesOrder, user_id: int) -> None:
    """draft -> confirmed, removing every line from stock.

    Raises InsufficientStock if any line cannot be fulfilled. The caller must
    roll back, which undoes the status change and any lines already applied.
    """
    result = db.execute(
        update(SalesOrder)
        .where(SalesOrder.id == order.id, SalesOrder.status == SOStatus.draft)
        .values(status=SOStatus.confirmed, confirmed_at=_now())
    )
    if result.rowcount == 0:
        raise InvalidTransition(
            f"Sales order {order.id} is not in draft status and cannot be confirmed"
        )
    for item in order.items:
        apply_movement(
            db,
            product_id=item.product_id,
            warehouse_id=order.warehouse_id,
            change=-item.quantity,
            reason=MovementReason.sale,
            reference_type="sales_order",
            reference_id=order.id,
            user_id=user_id,
        )


def cancel_sales_order(db: Session, order: SalesOrder, user_id: int) -> None:
    """Cancel a draft (no stock effect) or a confirmed order (stock returned)."""
    was = db.scalar(select(SalesOrder.status).where(SalesOrder.id == order.id))
    if was not in (SOStatus.draft, SOStatus.confirmed):
        raise InvalidTransition(
            f"Sales order {order.id} is {was.value if was else 'missing'} "
            "and cannot be cancelled"
        )
    result = db.execute(
        update(SalesOrder)
        .where(SalesOrder.id == order.id, SalesOrder.status == was)
        .values(status=SOStatus.cancelled)
    )
    if result.rowcount == 0:
        raise InvalidTransition(
            f"Sales order {order.id} changed state concurrently; try again"
        )
    if was == SOStatus.confirmed:
        for item in order.items:
            apply_movement(
                db,
                product_id=item.product_id,
                warehouse_id=order.warehouse_id,
                change=item.quantity,
                reason=MovementReason.sale_cancellation,
                reference_type="sales_order",
                reference_id=order.id,
                user_id=user_id,
            )
