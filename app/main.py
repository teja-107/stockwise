import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import auth, products, purchase_orders, reports, sales_orders, warehouses

app = FastAPI(
    title="StockWise",
    description="Inventory and order management API with transactional stock safety.",
    version="1.0.0",
)

# Comma-separated list of allowed frontend origins, e.g.
# CORS_ORIGINS=http://localhost:5173,https://stockwise.vercel.app
_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_methods=["*"],
    allow_headers=["*"],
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