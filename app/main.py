from fastapi import FastAPI

from app.routers import auth, products, purchase_orders, reports, sales_orders, warehouses

app = FastAPI(
    title="StockWise",
    description="Inventory and order management API with transactional stock safety.",
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(products.router)
app.include_router(warehouses.router)
app.include_router(purchase_orders.router)
app.include_router(sales_orders.router)
app.include_router(reports.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
