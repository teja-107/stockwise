"""Many simultaneous orders competing for limited stock must never oversell."""

import threading
from decimal import Decimal

from sqlalchemy import func, select

from app.models import (
    Product,
    Role,
    SalesOrder,
    SalesOrderItem,
    SOStatus,
    Stock,
    StockMovement,
    User,
    Warehouse,
)
from app.services import inventory


def test_concurrent_confirms_never_oversell(session_factory):
    available = 5
    attempts = 12

    with session_factory() as db:
        wh = Warehouse(name="Main")
        prod = Product(sku="HOT", name="Hot item", price=Decimal("1.00"))
        owner = User(email="owner@example.com", hashed_password="x", role=Role.admin)
        db.add_all([wh, prod, owner])
        db.flush()
        db.add(Stock(product_id=prod.id, warehouse_id=wh.id, quantity=available))
        order_ids = []
        for i in range(attempts):
            so = SalesOrder(
                customer_name=f"c{i}",
                warehouse_id=wh.id,
                created_by=owner.id,
                items=[
                    SalesOrderItem(product_id=prod.id, quantity=1, unit_price=Decimal("1.00"))
                ],
            )
            db.add(so)
            db.flush()
            order_ids.append(so.id)
        db.commit()
        product_id, warehouse_id = prod.id, wh.id

    results = []
    lock = threading.Lock()
    barrier = threading.Barrier(attempts)

    def worker(order_id):
        barrier.wait()
        with session_factory() as db:
            order = db.get(SalesOrder, order_id)
            _ = order.items  # load lines before the write transaction starts
            try:
                inventory.confirm_sales_order(db, order, user_id=None)
                db.commit()
                outcome = "ok"
            except inventory.InsufficientStock:
                db.rollback()
                outcome = "insufficient"
        with lock:
            results.append(outcome)

    threads = [threading.Thread(target=worker, args=(oid,)) for oid in order_ids]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert results.count("ok") == available
    assert results.count("insufficient") == attempts - available

    with session_factory() as db:
        qty = db.scalar(
            select(Stock.quantity).where(
                Stock.product_id == product_id, Stock.warehouse_id == warehouse_id
            )
        )
        assert qty == 0
        confirmed = db.scalar(
            select(func.count()).select_from(SalesOrder).where(SalesOrder.status == SOStatus.confirmed)
        )
        assert confirmed == available
        ledger = db.scalar(select(func.sum(StockMovement.change)))
        assert ledger == -available
