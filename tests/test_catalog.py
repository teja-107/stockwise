def test_create_and_get_product(client, admin):
    r = client.post(
        "/products",
        json={"sku": "ABC", "name": "Thing", "price": "3.50", "reorder_level": 1},
        headers=admin,
    )
    assert r.status_code == 201
    pid = r.json()["id"]
    got = client.get(f"/products/{pid}", headers=admin).json()
    assert got["sku"] == "ABC" and got["price"] == "3.50"


def test_duplicate_sku_conflict(client, admin):
    body = {"sku": "ABC", "name": "Thing", "price": "3.50"}
    assert client.post("/products", json=body, headers=admin).status_code == 201
    assert client.post("/products", json=body, headers=admin).status_code == 409


def test_negative_price_rejected(client, admin):
    r = client.post(
        "/products", json={"sku": "N", "name": "Neg", "price": "-1"}, headers=admin
    )
    assert r.status_code == 422


def test_search_products(client, admin, setup_data):
    r = client.get("/products", params={"q": "gad"}, headers=admin)
    assert [p["sku"] for p in r.json()] == ["GAD-1"]


def test_staff_cannot_delete_product_or_create_warehouse(client, staff, setup_data):
    assert client.delete(f"/products/{setup_data['p1']}", headers=staff).status_code == 403
    r = client.post("/warehouses", json={"name": "Second"}, headers=staff)
    assert r.status_code == 403


def test_staff_can_create_and_update_products(client, staff, setup_data):
    r = client.patch(
        f"/products/{setup_data['p1']}", json={"name": "Renamed"}, headers=staff
    )
    assert r.status_code == 200 and r.json()["name"] == "Renamed"


def test_admin_can_delete_unused_product(client, admin, setup_data):
    assert client.delete(f"/products/{setup_data['p2']}", headers=admin).status_code == 204
    assert client.get(f"/products/{setup_data['p2']}", headers=admin).status_code == 404


def test_cannot_delete_product_with_history(client, admin, stocked):
    r = client.delete(f"/products/{stocked['p1']}", headers=admin)
    assert r.status_code == 409
