def test_first_user_is_admin_then_staff(client):
    r1 = client.post("/auth/register", json={"email": "a@x.com", "password": "password123"})
    r2 = client.post("/auth/register", json={"email": "b@x.com", "password": "password123"})
    assert r1.status_code == 201 and r1.json()["role"] == "admin"
    assert r2.status_code == 201 and r2.json()["role"] == "staff"


def test_duplicate_email_rejected(client):
    body = {"email": "a@x.com", "password": "password123"}
    assert client.post("/auth/register", json=body).status_code == 201
    assert client.post("/auth/register", json=body).status_code == 409


def test_short_password_rejected(client):
    r = client.post("/auth/register", json={"email": "a@x.com", "password": "short"})
    assert r.status_code == 422


def test_login_and_me(client, admin):
    r = client.get("/auth/me", headers=admin)
    assert r.status_code == 200
    assert r.json()["email"] == "admin@example.com"


def test_wrong_password(client, admin):
    r = client.post(
        "/auth/login", data={"username": "admin@example.com", "password": "wrongpass1"}
    )
    assert r.status_code == 401


def test_protected_route_needs_token(client):
    assert client.get("/products").status_code == 401
    r = client.get("/products", headers={"Authorization": "Bearer garbage"})
    assert r.status_code == 401
