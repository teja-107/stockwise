from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=255)
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    reorder_level: int = Field(default=0, ge=0)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    reorder_level: int | None = Field(default=None, ge=0)


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    price: Decimal
    reorder_level: int


class WarehouseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    location: str = Field(default="", max_length=255)


class WarehouseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    location: str


class StockOut(BaseModel):
    product_id: int
    warehouse_id: int
    quantity: int


class AdjustmentIn(BaseModel):
    product_id: int
    warehouse_id: int
    change: int = Field(description="Positive to add stock, negative to remove")
    note: str = ""
