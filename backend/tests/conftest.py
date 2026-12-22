from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import clock
from app.database import Base, get_db
from app.main import app


class FakeClock:
    """Controllable 'now' so missed/overdue rules are deterministic (Monday 4 Mar 2030, 10:00)."""

    def __init__(self):
        self.current = datetime(2030, 3, 4, 10, 0)

    def set(self, value: datetime):
        self.current = value


@pytest.fixture()
def fake_clock(monkeypatch):
    fc = FakeClock()
    monkeypatch.setattr(clock, "now", lambda: fc.current)
    return fc


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture()
def client(db_session, fake_clock):
    def override():
        yield db_session

    app.dependency_overrides[get_db] = override
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


def make_user(client, email="ayesha@example.com", name="Ayesha Khan", password="Secret123"):
    res = client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture()
def auth(client):
    return make_user(client)


@pytest.fixture()
def other_auth(client):
    return make_user(client, email="bilal@example.com", name="Bilal Ahmed")


@pytest.fixture()
def subject(client, auth):
    res = client.post("/api/subjects", headers=auth, json={
        "name": "Data Structures", "weak_topics": "Graphs, Dynamic programming",
        "hours_per_week": 8, "exam_date": "2030-03-20"})
    assert res.status_code == 201, res.text
    return res.json()
