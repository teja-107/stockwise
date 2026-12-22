from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Stock(Base):
    """Fast summary of on-hand quantity per product per warehouse.

    The StockMovement ledger is the source of truth; this table is kept in
    sync with it inside the same transaction.
    """

    __tablename__ = "stock"
    __table_args__ = (
        UniqueConstraint("product_id", "warehouse_id", name="uq_stock_product_wh"),
        CheckConstraint("quantity >= 0", name="ck_stock_nonneg"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"))
    quantity: Mapped[int] = mapped_column(default=0)

    product = relationship("Product")
    warehouse = relationship("Warehouse")
