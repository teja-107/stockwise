import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401
from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def engine(tmp_path):
    # File-based SQLite (not :memory:) so multiple threads/sessions share one DB.
    eng = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )

    @event.listens_for(eng, "connect")
    def _fk(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def client(session_factory):
    def override():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _register_and_login(client, email, password="password123"):
    client.post("/auth/register", json={"email": email, "password": password})
    res = client.post("/auth/login", data={"username": email, "password": password})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture()
def admin(client):
    """First registered user is the admin."""
    return _register_and_login(client, "admin@example.com")


@pytest.fixture()
def staff(client, admin):
    return _register_and_login(client, "staff@example.com")


@pytest.fixture()
def setup_data(client, admin):
    """One warehouse and two products; returns their ids."""
    wh = client.post("/warehouses", json={"name": "Main", "location": "Chennai"}, headers=admin)
    p1 = client.post(
        "/products",
        json={"sku": "WID-1", "name": "Widget", "price": "9.99", "reorder_level": 5},
        headers=admin,
    )
    p2 = client.post(
        "/products",
        json={"sku": "GAD-1", "name": "Gadget", "price": "19.50", "reorder_level": 2},
        headers=admin,
    )
    return {"wh": wh.json()["id"], "p1": p1.json()["id"], "p2": p2.json()["id"]}


@pytest.fixture()
def stocked(client, admin, setup_data):
    """Receive 10 of product 1 and 3 of product 2 into the warehouse."""
    po = client.post(
        "/purchase-orders",
        json={
            "supplier_name": "Acme",
            "warehouse_id": setup_data["wh"],
            "items": [
                {"product_id": setup_data["p1"], "quantity": 10, "unit_cost": "5.00"},
                {"product_id": setup_data["p2"], "quantity": 3, "unit_cost": "12.00"},
            ],
        },
        headers=admin,
    ).json()
    res = client.post(f"/purchase-orders/{po['id']}/receive", headers=admin)
    assert res.status_code == 200
    return setup_data
