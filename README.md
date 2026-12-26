# StockWise – Inventory Management System

StockWise is an inventory management application I built to manage products, warehouses, purchase orders and sales orders.

The main thing I wanted to get right was stock handling. When multiple orders are placed at the same time, the available stock should not go below zero. Every stock update is also recorded so that changes can be tracked later.

**Live application:** https://stockwise-frontend-mjskawp61-teja-107.vercel.app

**API documentation:** https://stockwise-dshc.onrender.com/docs

## Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy
- **Frontend:** React, Vite, CSS
- **Database:** PostgreSQL (deployed), SQLite (local development)
- **Authentication:** JWT, bcrypt
- **Database migrations:** Alembic
- **Testing:** pytest
- **Deployment:** Render, Vercel
- **Other tools:** Docker, GitHub Actions

## Features

- User registration and login with JWT authentication.
- Two roles: admin and staff, with different permissions.
- Create, view, update and delete products.
- Manage multiple warehouses.
- Track stock separately for each product in each warehouse.
- Create purchase orders and receive stock into a warehouse.
- Create sales orders and confirm or cancel them.
- View stock movements and track why stock changed.
- Check products that have reached their reorder level.
- Admin-only manual stock adjustments.

## Handling Stock Updates

One of the parts I spent more time working on was making sure stock remains consistent when orders are processed.

For example, if there are only 5 units available and multiple orders try to purchase them at the same time, the system should not allow more than 5 units to be sold.

I handled this using:

- **Conditional database updates:** Stock is deducted only when enough quantity is available.
- **Database transactions:** Order status, stock quantity and stock movement records are updated together. If something fails, the transaction is rolled back.
- **Status checks:** Orders cannot be confirmed or received more than once.
- **Database constraints:** Prevent negative stock and invalid quantities.
- **Stock movement ledger:** Every stock change is recorded with its reason and reference.

I also wrote a concurrency test that sends 12 simultaneous order confirmations when only 5 units are available. Exactly 5 confirmations should succeed.

## Screenshots

### Dashboard
![Dashboard](dashboard.png)

### Products and Warehouses
![Products](products.png)    ![Warehouses](warehouse.png)

### Purchase and Sales Orders
![Purchase Orders](purchase_orders.png)   ![Sales Orders](sales_orders.png)

### Stock Ledger
![Stock Ledger](stock_ledger.png)


### API Documentation
![API Documentation - Part 1](api-docs-1.png)
![API Documentation - Part 2](api-docs-2.png)

## Running Locally

Clone the repository:

```bash
git clone https://github.com/teja-107/stockwise.git
cd stockwise
```

Create and activate a virtual environment:

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate
```

Install the backend dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file using `.env.example` as a reference and configure the required environment variables.

Run database migrations:

```bash
alembic upgrade head
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

The API documentation will be available at:

`http://localhost:8000/docs`

### Running the frontend

Open another terminal:

```bash
cd frontend
npm install
```

Create a `.env` file inside the frontend folder:

```env
VITE_API_URL=http://localhost:8000
```

Start the frontend:

```bash
npm run dev
```

The frontend will be available at `http://localhost:5173`.

## Running Tests

Run the backend test suite using:

```bash
pytest
```

## Project Structure

```text
stockwise/
├── app/
│   ├── models/
│   ├── routers/
│   ├── schemas/
│   ├── services/
│   ├── config.py
│   ├── database.py
│   ├── deps.py
│   └── main.py
├── alembic/
├── tests/
├── frontend/
│   ├── public/
│   ├── src/
│   └── package.json
├── .github/
│   └── workflows/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```
