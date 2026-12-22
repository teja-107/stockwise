def _stock(client, headers, product_id):
    rows = client.get(f"/stock/{product_id}", headers=headers).json()
    return sum(r["quantity"] for r in rows)


def _sales_order(client, headers, wh, lines):
    r = client.post(
        "/sales-orders",
        json={
            "customer_name": "Cust",
            "warehouse_id": wh,
            "items": [{"product_id": p, "quantity": q} for p, q in lines],
        },
        headers=headers,
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_receiving_purchase_order_adds_stock_and_ledger(client, admin, stocked):
    assert _stock(client, admin, stocked["p1"]) == 10
    assert _stock(client, admin, stocked["p2"]) == 3
    moves = client.get("/movements", headers=admin).json()
    assert len(moves) == 2
    assert {m["reason"] for m in moves} == {"purchase_receipt"}
    assert all(m["change"] > 0 for m in moves)


def test_purchase_order_cannot_be_received_twice(client, admin, setup_data):
    po = client.post(
        "/purchase-orders",
        json={
            "supplier_name": "Acme",
            "warehouse_id": setup_data["wh"],
            "items": [{"product_id": setup_data["p1"], "quantity": 4, "unit_cost": "1"}],
        },
        headers=admin,
    ).json()
    assert client.post(f"/purchase-orders/{po['id']}/receive", headers=admin).status_code == 200
    assert client.post(f"/purchase-orders/{po['id']}/receive", headers=admin).status_code == 409
    assert _stock(client, admin, setup_data["p1"]) == 4


def test_cancelled_purchase_order_cannot_be_received(client, admin, setup_data):
    po = client.post(
        "/purchase-orders",
        json={
            "supplier_name": "Acme",
            "warehouse_id": setup_data["wh"],
            "items": [{"product_id": setup_data["p1"], "quantity": 4, "unit_cost": "1"}],
        },
        headers=admin,
    ).json()
    assert client.post(f"/purchase-orders/{po['id']}/cancel", headers=admin).status_code == 200
    assert client.post(f"/purchase-orders/{po['id']}/receive", headers=admin).status_code == 409
    assert _stock(client, admin, setup_data["p1"]) == 0


def test_confirm_sales_order_reduces_stock(client, staff, stocked):
    so = _sales_order(client, staff, stocked["wh"], [(stocked["p1"], 4)])
    r = client.post(f"/sales-orders/{so['id']}/confirm", headers=staff)
    assert r.status_code == 200 and r.json()["status"] == "confirmed"
    assert _stock(client, staff, stocked["p1"]) == 6
    sale_moves = [
        m for m in client.get("/movements", headers=staff).json() if m["reason"] == "sale"
    ]
    assert len(sale_moves) == 1 and sale_moves[0]["change"] == -4


def test_insufficient_stock_rejected_and_nothing_changes(client, staff, stocked):
    so = _sales_order(client, staff, stocked["wh"], [(stocked["p1"], 11)])
    r = client.post(f"/sales-orders/{so['id']}/confirm", headers=staff)
    assert r.status_code == 409
    assert _stock(client, staff, stocked["p1"]) == 10
    fetched = client.get(f"/sales-orders/{so['id']}", headers=staff).json()
    assert fetched["status"] == "draft"


def test_multi_line_order_is_all_or_nothing(client, staff, stocked):
    # First line is fine (5 of 10), second line is impossible (4 of 3).
    so = _sales_order(
        client, staff, stocked["wh"], [(stocked["p1"], 5), (stocked["p2"], 4)]
    )
    assert client.post(f"/sales-orders/{so['id']}/confirm", headers=staff).status_code == 409
    assert _stock(client, staff, stocked["p1"]) == 10  # first line rolled back
    assert _stock(client, staff, stocked["p2"]) == 3
    sale_moves = [
        m for m in client.get("/movements", headers=staff).json() if m["reason"] == "sale"
    ]
    assert sale_moves == []
    assert client.get(f"/sales-orders/{so['id']}", headers=staff).json()["status"] == "draft"


def test_order_cannot_be_confirmed_twice(client, staff, stocked):
    so = _sales_order(client, staff, stocked["wh"], [(stocked["p1"], 2)])
    assert client.post(f"/sales-orders/{so['id']}/confirm", headers=staff).status_code == 200
    assert client.post(f"/sales-orders/{so['id']}/confirm", headers=staff).status_code == 409
    assert _stock(client, staff, stocked["p1"]) == 8


def test_cancelling_confirmed_order_restores_stock(client, staff, stocked):
    so = _sales_order(client, staff, stocked["wh"], [(stocked["p1"], 3)])
    client.post(f"/sales-orders/{so['id']}/confirm", headers=staff)
    assert _stock(client, staff, stocked["p1"]) == 7
    r = client.post(f"/sales-orders/{so['id']}/cancel", headers=staff)
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert _stock(client, staff, stocked["p1"]) == 10
    # cancelling again is an invalid transition
    assert client.post(f"/sales-orders/{so['id']}/cancel", headers=staff).status_code == 409


def test_cancelling_draft_order_has_no_stock_effect(client, staff, stocked):
    so = _sales_order(client, staff, stocked["wh"], [(stocked["p1"], 3)])
    assert client.post(f"/sales-orders/{so['id']}/cancel", headers=staff).status_code == 200
    assert _stock(client, staff, stocked["p1"]) == 10


def test_selling_product_with_no_stock_row_fails(client, staff, setup_data):
    so = _sales_order(client, staff, setup_data["wh"], [(setup_data["p1"], 1)])
    assert client.post(f"/sales-orders/{so['id']}/confirm", headers=staff).status_code == 409


def test_sales_price_is_snapshotted(client, admin, stocked):
    so = _sales_order(client, admin, stocked["wh"], [(stocked["p1"], 1)])
    client.patch(f"/products/{stocked['p1']}", json={"price": "99.00"}, headers=admin)
    fetched = client.get(f"/sales-orders/{so['id']}", headers=admin).json()
    assert fetched["items"][0]["unit_price"] == "9.99"


def test_low_stock_report(client, admin, stocked):
    # p1: 10 on hand, reorder 5 -> fine. p2: 3 on hand, reorder 2 -> fine.
    assert client.get("/reports/low-stock", headers=admin).json() == []
    so = _sales_order(client, admin, stocked["wh"], [(stocked["p1"], 6)])
    client.post(f"/sales-orders/{so['id']}/confirm", headers=admin)
    report = client.get("/reports/low-stock", headers=admin).json()
    assert [r["sku"] for r in report] == ["WID-1"]
    assert report[0]["total_quantity"] == 4


def test_adjustment_is_admin_only_and_cannot_go_negative(client, admin, staff, stocked):
    body = {"product_id": stocked["p1"], "warehouse_id": stocked["wh"], "change": -2}
    assert client.post("/stock/adjust", json=body, headers=staff).status_code == 403
    assert client.post("/stock/adjust", json=body, headers=admin).status_code == 201
    assert _stock(client, admin, stocked["p1"]) == 8
    too_much = {**body, "change": -100}
    assert client.post("/stock/adjust", json=too_much, headers=admin).status_code == 409
    assert _stock(client, admin, stocked["p1"]) == 8


def test_ledger_always_matches_stock_summary(client, staff, admin, stocked):
    so = _sales_order(client, staff, stocked["wh"], [(stocked["p1"], 3), (stocked["p2"], 1)])
    client.post(f"/sales-orders/{so['id']}/confirm", headers=staff)
    client.post(
        "/stock/adjust",
        json={"product_id": stocked["p1"], "warehouse_id": stocked["wh"], "change": 5},
        headers=admin,
    )
    moves = client.get("/movements", headers=admin).json()
    for pid in (stocked["p1"], stocked["p2"]):
        ledger_total = sum(m["change"] for m in moves if m["product_id"] == pid)
        assert ledger_total == _stock(client, admin, pid)
