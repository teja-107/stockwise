# StockWise

Inventory and order management REST API built with **FastAPI**, **SQLAlchemy 2.0**, **SQLite** (Postgres-ready), **Alembic**, **JWT auth**, **pytest** and **Docker**.

Its core guarantee: **stock can never go negative, even under concurrent orders**, and every stock change is recorded in an append-only ledger.

## Features

- Products (SKU, price, reorder level) and warehouses
- Stock tracked per product per warehouse
- **Purchase orders**: draft → received (stock goes up) or cancelled
- **Sales orders**: draft → confirmed (stock goes down, rejected if insufficient) or cancelled (stock returned)
- **Stock movement ledger**: every change recorded with reason, reference, user and time
- Low-stock report (total across warehouses vs. reorder level)
- Admin-only manual stock adjustments
- Roles: `admin` (everything) and `staff` (orders and product edits; cannot delete products, create warehouses or adjust stock)
- JWT authentication, bcrypt password hashing

## How the stock safety works

1. **Conditional update.** Removing stock runs
   `UPDATE stock SET quantity = quantity - :n WHERE product_id = :p AND warehouse_id = :w AND quantity >= :n`.
   If no row matches, there isn't enough stock, so the request fails. Two simultaneous orders for the last units cannot both succeed, because the database serializes the updates and the second one finds too little stock.
2. **One transaction per operation.** Confirming an order changes its status, updates every stock row and writes every ledger row in a single transaction. If any line fails, everything rolls back (all-or-nothing).
3. **Guarded state transitions.** Status changes are also conditional updates (`... WHERE status = 'draft'`), so an order can't be received or confirmed twice.
4. **Ledger as source of truth.** `stock_movements` is append-only; the `stock` table is a fast summary kept in sync in the same transaction. A test verifies that the ledger total always equals the stock summary.
5. **Database constraints as a backstop.** `CHECK (quantity >= 0)` on stock, positive quantities on order lines, unique `(product, warehouse)`.

The concurrency test fires 12 simultaneous confirmations at 5 units of stock and asserts that exactly 5 succeed.

## Project layout

```
app/
  main.py             FastAPI app and routers
  config.py           settings from environment / .env
  database.py         engine, session, Base
  deps.py             current-user and admin-only dependencies
  models/             SQLAlchemy models
  schemas/            Pydantic request/response models
  routers/            auth, products, warehouses, purchase_orders, sales_orders, reports
  services/
    inventory.py      the transactional stock logic
    security.py       password hashing and JWT
alembic/              migrations
tests/                pytest suite (auth, catalog, inventory flow, concurrency)
Dockerfile, docker-compose.yml
```

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # then set a real SECRET_KEY
alembic upgrade head               # create the database
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs for the interactive API docs.

## Run with Docker

```bash
SECRET_KEY="$(openssl rand -hex 32)" docker compose up --build
```

Migrations run automatically on container start. Data is kept in a named volume.

## Run the tests

```bash
pytest
```

## Quick tour

The **first account you register becomes the admin**; later accounts are staff.

```bash
# 1. register and log in
curl -X POST localhost:8000/auth/register -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.com","password":"password123"}'
TOKEN=$(curl -s -X POST localhost:8000/auth/login \
  -d 'username=admin@example.com&password=password123' | python -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
AUTH="Authorization: Bearer $TOKEN"

# 2. warehouse + product
curl -X POST localhost:8000/warehouses -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"name":"Main","location":"Chennai"}'
curl -X POST localhost:8000/products -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"sku":"WID-1","name":"Widget","price":"9.99","reorder_level":5}'

# 3. buy stock: create a purchase order, then receive it
curl -X POST localhost:8000/purchase-orders -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"supplier_name":"Acme","warehouse_id":1,"items":[{"product_id":1,"quantity":10,"unit_cost":"5.00"}]}'
curl -X POST localhost:8000/purchase-orders/1/receive -H "$AUTH"

# 4. sell: create a sales order, then confirm it
curl -X POST localhost:8000/sales-orders -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"customer_name":"Ravi","warehouse_id":1,"items":[{"product_id":1,"quantity":4}]}'
curl -X POST localhost:8000/sales-orders/1/confirm -H "$AUTH"

# 5. inspect
curl localhost:8000/stock/1 -H "$AUTH"
curl localhost:8000/movements -H "$AUTH"
curl localhost:8000/reports/low-stock -H "$AUTH"
```

## API overview

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Products | `POST/GET /products`, `GET/PATCH/DELETE /products/{id}` (delete: admin) |
| Warehouses | `POST /warehouses` (admin), `GET /warehouses`, `GET /warehouses/{id}/stock` |
| Purchase orders | `POST/GET /purchase-orders`, `GET /purchase-orders/{id}`, `POST .../receive`, `POST .../cancel` |
| Sales orders | `POST/GET /sales-orders`, `GET /sales-orders/{id}`, `POST .../confirm`, `POST .../cancel` |
| Stock and reports | `GET /stock/{product_id}`, `GET /movements`, `GET /reports/low-stock`, `POST /stock/adjust` (admin) |

## Design decisions and next steps

- **SQLite for simplicity.** Set `DATABASE_URL` to a Postgres URL (and add `psycopg`) to switch; the conditional-update approach works the same. On Postgres you could additionally use `SELECT ... FOR UPDATE` for stricter locking.
- **Open registration** keeps the demo simple. A production system would restrict who can register and let admins assign roles.
- **Possible extensions:** stock transfers between warehouses, partial receipts, order line pricing discounts, refresh tokens, rate limiting, pagination metadata, structured logging.
