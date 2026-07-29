def test_register_and_login(client):
    resp = client.post("/api/v1/auth/register", json={
        "full_name": "Jane Doe", "email": "jane@example.com", "password": "SecurePass1",
    })
    assert resp.status_code == 201
    assert resp.json()["email"] == "jane@example.com"
    assert resp.json()["role"] == "candidate"

    login = client.post("/api/v1/auth/login", data={"username": "jane@example.com", "password": "SecurePass1"})
    assert login.status_code == 200
    assert "access_token" in login.json()


def test_duplicate_registration_rejected(client):
    payload = {"full_name": "Jane Doe", "email": "dupe@example.com", "password": "SecurePass1"}
    client.post("/api/v1/auth/register", json=payload)
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 400


def test_login_wrong_password_rejected(client):
    client.post("/api/v1/auth/register", json={
        "full_name": "Jane Doe", "email": "jane2@example.com", "password": "SecurePass1",
    })
    resp = client.post("/api/v1/auth/login", data={"username": "jane2@example.com", "password": "WrongPass"})
    assert resp.status_code == 401


def test_me_requires_auth(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_me_with_valid_token(client, registered_user):
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {registered_user['token']}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == registered_user["email"]
