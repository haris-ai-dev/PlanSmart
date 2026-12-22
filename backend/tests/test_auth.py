from tests.conftest import make_user


def test_register_returns_token_and_hashes_password(client, db_session):
    res = client.post("/api/auth/register", json={"name": "Ayesha Khan", "email": "A@Example.com", "password": "Secret123"})
    assert res.status_code == 201
    body = res.json()
    assert body["token_type"] == "bearer" and body["user"]["email"] == "a@example.com"
    from app.models import User
    stored = db_session.query(User).one().hashed_password
    assert stored != "Secret123" and stored.startswith("$2")


def test_duplicate_registration_returns_409(client):
    make_user(client)
    res = client.post("/api/auth/register", json={"name": "Someone", "email": "ayesha@example.com", "password": "Secret123"})
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"


def test_weak_password_is_rejected_with_422(client):
    res = client.post("/api/auth/register", json={"name": "Ayesha", "email": "a@example.com", "password": "short"})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_login_success_and_wrong_password(client):
    make_user(client)
    ok = client.post("/api/auth/login", json={"email": "ayesha@example.com", "password": "Secret123"})
    assert ok.status_code == 200 and ok.json()["access_token"]
    bad = client.post("/api/auth/login", json={"email": "ayesha@example.com", "password": "Wrong1234"})
    assert bad.status_code == 401 and bad.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_me_requires_valid_token(client, auth):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    me = client.get("/api/auth/me", headers=auth)
    assert me.status_code == 200 and me.json()["name"] == "Ayesha Khan"


def test_update_profile_daily_hours(client, auth):
    res = client.patch("/api/auth/me", headers=auth, json={"daily_study_hours": 6})
    assert res.status_code == 200 and res.json()["daily_study_hours"] == 6
    assert client.patch("/api/auth/me", headers=auth, json={"daily_study_hours": 40}).status_code == 422
