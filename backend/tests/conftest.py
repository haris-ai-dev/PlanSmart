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


# ---- AI test support ---------------------------------------------------------
import json  # noqa: E402

import httpx  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.services import ai_client, ai_service  # noqa: E402


@pytest.fixture(autouse=True)
def _isolated_ai_settings(monkeypatch):
    """Tests never use a real .env key: AI is 'none' unless a test enables it."""
    monkeypatch.setenv("AI_PROVIDER", "none")
    monkeypatch.setenv("AI_API_KEY", "")
    monkeypatch.setenv("AI_RETRY_BACKOFF_SECONDS", "0")
    get_settings.cache_clear()
    ai_service.reset_usage()
    yield
    get_settings.cache_clear()
    ai_service.reset_usage()


class AIMock:
    """Stands in for the provider's HTTP API and records every request."""

    def __init__(self):
        self.calls = []
        self.responder = None

    def __call__(self, request: httpx.Request):
        self.calls.append(request)
        return self.responder(request)

    def prompt(self, index=-1) -> str:
        body = json.loads(self.calls[index].content)
        return json.dumps(body)


def enable_ai(monkeypatch, provider="groq", **extra):
    monkeypatch.setenv("AI_PROVIDER", provider)
    monkeypatch.setenv("AI_API_KEY", "test-key-123")
    for key, value in extra.items():
        monkeypatch.setenv(key.upper(), str(value))
    get_settings.cache_clear()


@pytest.fixture()
def ai(monkeypatch):
    enable_ai(monkeypatch)
    mock = AIMock()
    monkeypatch.setattr(ai_client, "_TRANSPORT", httpx.MockTransport(mock))
    return mock


def groq_reply(content):
    text = content if isinstance(content, str) else json.dumps(content)
    return httpx.Response(200, json={"choices": [{"message": {"content": text}, "finish_reason": "stop"}], "usage": {"total_tokens": 50}})
