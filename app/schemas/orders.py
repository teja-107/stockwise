from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.movement import MovementReason
from app.models.purchase_order import POStatus
from app.models.sales_order import SOStatus


class POItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    unit_cost: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class POItemOut(POItemIn):
    model_config = ConfigDict(from_attributes=True)

    id: int


class PurchaseOrderCreate(BaseModel):
    supplier_name: str = Field(min_length=1, max_length=255)
    warehouse_id: int
    items: list[POItemIn] = Field(min_length=1)


class PurchaseOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    supplier_name: str
    warehouse_id: int
    status: POStatus
    created_at: datetime
    received_at: datetime | None
    items: list[POItemOut]


class SOItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class SOItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    quantity: int
    unit_price: Decimal


class SalesOrderCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=255)
    warehouse_id: int
    items: list[SOItemIn] = Field(min_length=1)


class SalesOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    warehouse_id: int
    status: SOStatus
    created_at: datetime
    confirmed_at: datetime | None
    items: list[SOItemOut]


class MovementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    warehouse_id: int
    change: int
    reason: MovementReason
    reference_type: str | None
    reference_id: int | None
    user_id: int | None
    created_at: datetime


class LowStockItem(BaseModel):
    product_id: int
    sku: str
    name: str
    total_quantity: int
    reorder_level: int
