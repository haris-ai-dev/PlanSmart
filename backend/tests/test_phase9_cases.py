"""Phase 9 formal test cases (API + database level). Each test records its actual observations via `tc.note`.

Every request uses a fresh database session (like production), so persistence is really verified.
"""
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from app.database import Base, get_db
from app.main import app
from app.models import Exam, PomodoroSession, StudySession, Subject, Task, User, WeeklyProgress
from tests.conftest import enable_ai, groq_reply

H = lambda tok: {"Authorization": f"Bearer {tok}"}  # noqa: E731


@pytest.fixture()
def p9(fake_clock):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)

    def override():
        db = Session()
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    client = TestClient(app, raise_server_exceptions=False)
    yield SimpleNamespace(c=client, Session=Session, clock=fake_clock)
    app.dependency_overrides.clear()
    engine.dispose()


def register(p9, email="student.a@example.com", name="Student A", pw="Secret123"):
    r = p9.c.post("/api/auth/register", json={"name": name, "email": email, "password": pw})
    assert r.status_code == 201, r.text
    return H(r.json()["access_token"])


def subject(p9, h, name="Data Structures", exam="2030-03-20", weak="Graphs, Dynamic programming", hours=8):
    r = p9.c.post("/api/subjects", headers=h, json={"name": name, "weak_topics": weak, "hours_per_week": hours, "exam_date": exam})
    assert r.status_code == 201, r.text
    return r.json()


def item(sid, day, start, end, topic="Topic"):
    return {"subject_id": sid, "topic": topic, "session_date": day, "start_time": start, "end_time": end}


def save(p9, h, *items):
    r = p9.c.post("/api/study-plans/save", headers=h, json={"sessions": list(items)})
    assert r.status_code == 201, r.text
    return r.json()["sessions"]


def count(p9, model):
    with p9.Session() as db:
        return db.query(model).count()


def ai_plan(sid):
    return {"sessions": [
        {"subject_id": sid, "topic": "Graphs", "session_date": "2030-03-05", "start_time": "16:00", "end_time": "17:00", "priority": "high", "break_after_minutes": 10},
        {"subject_id": sid, "topic": "Dynamic programming", "session_date": "2030-03-05", "start_time": "17:10", "end_time": "18:10", "priority": "medium", "break_after_minutes": 0},
        {"subject_id": sid, "topic": "Graphs", "session_date": "2030-03-06", "start_time": "16:00", "end_time": "17:00", "priority": "high", "break_after_minutes": 0},
    ], "notes": "Weak topics first."}


# =============================== TC-01 / TC-02 Authentication =========================
def test_tc01_student_registration(p9, tc):
    r = p9.c.post("/api/auth/register", json={"name": "Ayesha Khan", "email": "Ayesha@Example.com", "password": "Secret123"})
    assert r.status_code == 201
    body = r.json()
    assert body["access_token"] and body["user"]["email"] == "ayesha@example.com"
    assert "Secret123" not in r.text and "hashed_password" not in r.text
    with p9.Session() as db:
        user = db.query(User).one()
        assert user.hashed_password.startswith("$2") and user.hashed_password != "Secret123"
    me = p9.c.get("/api/auth/me", headers=H(body["access_token"]))
    assert me.status_code == 200 and me.json()["name"] == "Ayesha Khan"
    dup = p9.c.post("/api/auth/register", json={"name": "Again", "email": "ayesha@example.com", "password": "Secret123"})
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"
    tc.note("POST /api/auth/register -> 201 with JWT and profile; email normalised to lower case; password stored as bcrypt hash ($2...), never returned")
    tc.note("GET /api/auth/me with the token -> 200; duplicate registration -> 409 EMAIL_ALREADY_REGISTERED")


def test_tc02_invalid_login(p9, tc):
    register(p9)
    bad = p9.c.post("/api/auth/login", json={"email": "student.a@example.com", "password": "WrongPass9"})
    unknown = p9.c.post("/api/auth/login", json={"email": "nobody@example.com", "password": "WrongPass9"})
    assert bad.status_code == unknown.status_code == 401
    assert bad.json()["error"]["message"] == unknown.json()["error"]["message"] == "Email or password is incorrect."
    assert "access_token" not in bad.text
    assert p9.c.get("/api/subjects").status_code == 401
    ok = p9.c.post("/api/auth/login", json={"email": "STUDENT.A@example.com", "password": "Secret123"})
    assert ok.status_code == 200
    tc.note("Wrong password -> 401 'Email or password is incorrect.' (same message for unknown email, so accounts cannot be probed); no token issued")
    tc.note("Protected GET /api/subjects without a token -> 401; correct credentials (case-insensitive email) -> 200")


# =============================== TC-03..06 Subjects & exams ===========================
def test_tc03_subject_creation_and_retrieval(p9, tc):
    h = register(p9)
    s = subject(p9, h)
    again = p9.c.get("/api/subjects", headers=h).json()
    assert [x["name"] for x in again] == ["Data Structures"] and again[0]["weak_topics"] == "Graphs, Dynamic programming"
    assert again[0]["hours_per_week"] == 8 and again[0]["exam_date"] == "2030-03-20" and len(again[0]["exams"]) == 1
    with p9.Session() as db:
        row = db.get(Subject, s["id"])
        assert row.user_id == db.query(User).one().id and row.hours_per_week == 8
    tc.note("POST /api/subjects -> 201; a later GET (new DB session) returns the subject with weak topics, 8 h/week and exam date 2030-03-20")
    tc.note("SQLite row exists in subjects and belongs to the registered student (user_id matches); an exam row was created automatically")


def test_tc04_subject_update_and_deletion(p9, tc):
    h = register(p9)
    s = subject(p9, h)
    sess = save(p9, h, item(s["id"], "2030-03-05", "10:00:00", "11:00:00"))[0]
    p9.c.post("/api/pomodoro", headers=h, json={"duration_minutes": 25, "task_id": sess["tasks"][0]["id"]})
    up = p9.c.put(f"/api/subjects/{s['id']}", headers=h, json={"name": "Algorithms", "hours_per_week": 10, "weak_topics": "Sorting"})
    assert up.status_code == 200 and up.json()["name"] == "Algorithms"
    got = p9.c.get("/api/subjects", headers=h).json()[0]
    assert got["name"] == "Algorithms" and got["hours_per_week"] == 10 and got["weak_topics"] == "Sorting"
    assert p9.c.delete(f"/api/subjects/{s['id']}", headers=h).status_code == 204
    assert p9.c.get("/api/subjects", headers=h).json() == []
    assert (count(p9, Subject), count(p9, Exam), count(p9, StudySession), count(p9, Task)) == (0, 0, 0, 0)
    with p9.Session() as db:
        assert db.query(PomodoroSession).one().task_id is None
    tc.note("PUT /api/subjects/{id} -> 200 and the new name/hours/topics persist on re-read")
    tc.note("DELETE -> 204; subject, its exams, study sessions and tasks are all removed; the Pomodoro history row is kept with task_id=NULL")


def test_tc05_examination_creation(p9, tc):
    h = register(p9)
    s = subject(p9, h, exam=None)
    r = p9.c.post("/api/exams", headers=h, json={"subject_id": s["id"], "title": "Midterm", "exam_date": "2030-03-12", "notes": "Chapters 1-5"})
    assert r.status_code == 201
    listing = p9.c.get("/api/exams", headers=h).json()
    assert len(listing) == 1 and listing[0]["title"] == "Midterm" and listing[0]["exam_date"] == "2030-03-12" and listing[0]["notes"] == "Chapters 1-5"
    assert p9.c.get("/api/subjects", headers=h).json()[0]["exam_date"] == "2030-03-12"
    assert p9.c.post("/api/exams", headers=h, json={"subject_id": 9999, "exam_date": "2030-03-12"}).status_code == 404
    tc.note("POST /api/exams -> 201; GET /api/exams returns title 'Midterm', date 2030-03-12 and notes; the subject's exam_date now shows 2030-03-12")
    tc.note("Exam for a non-existent subject -> 404")


@pytest.mark.parametrize("path,payload,expected", [
    ("/api/subjects", {"name": "", "hours_per_week": 5}, 422),
    ("/api/subjects", {"name": "X"}, 422),
    ("/api/subjects", {"name": "X", "hours_per_week": 0}, 422),
    ("/api/subjects", {"name": "X", "hours_per_week": 61}, 422),
    ("/api/subjects", {"name": "X", "hours_per_week": "abc"}, 422),
    ("/api/subjects", {"name": "X", "hours_per_week": 5, "exam_date": "not-a-date"}, 422),
    ("/api/subjects", {"name": "X", "hours_per_week": 5, "exam_date": "2020-01-01"}, 422),
    ("/api/exams", {"subject_id": 1, "exam_date": "2020-01-01"}, 422),
    ("/api/exams", {"subject_id": 1}, 422),
])
def test_tc06_invalid_form_submission(p9, tc, path, payload, expected):
    h = register(p9)
    subject(p9, h, name="Existing", exam=None)
    before = (count(p9, Subject), count(p9, Exam))
    r = p9.c.post(path, headers=h, json=payload)
    assert r.status_code == expected and r.json()["error"]["message"]
    assert (count(p9, Subject), count(p9, Exam)) == before
    tc.note(f"POST {path} {json.dumps(payload)} -> {r.status_code} {r.json()['error']['code']}: '{r.json()['error']['message']}'; no record created")


# =============================== TC-08..10 AI planner =================================
VIOLATIONS = {
    "not JSON": "Sure! Here is your timetable.",
    "no sessions": {"sessions": []},
    "unknown subject": {"sessions": [{"subject_id": 999, "topic": "x", "session_date": "2030-03-05", "start_time": "16:00", "end_time": "17:00"}]},
    "outside study hours": {"sessions": [{"subject_id": "SID", "topic": "x", "session_date": "2030-03-05", "start_time": "04:00", "end_time": "05:00"}]},
    "overlapping sessions": {"sessions": [{"subject_id": "SID", "topic": "x", "session_date": "2030-03-05", "start_time": "16:00", "end_time": "17:00"}, {"subject_id": "SID", "topic": "y", "session_date": "2030-03-05", "start_time": "16:30", "end_time": "17:30"}]},
    "after the exam": {"sessions": [{"subject_id": "SID", "topic": "x", "session_date": "2030-03-21", "start_time": "16:00", "end_time": "17:00"}]},
    "exceeds daily limit": {"sessions": [{"subject_id": "SID", "topic": str(i), "session_date": "2030-03-05", "start_time": f"{8 + 2 * i:02d}:00", "end_time": f"{9 + 2 * i:02d}:00"} for i in range(4)]},
    "bad time format": {"sessions": [{"subject_id": "SID", "topic": "x", "session_date": "2030-03-05", "start_time": "4pm", "end_time": "5pm"}]},
}


@pytest.mark.parametrize("label", list(VIOLATIONS))
def test_tc08_ai_timetable_validation(p9, tc, ai, label):
    h = register(p9)
    s = subject(p9, h, exam="2030-03-20")
    payload = json.loads(json.dumps(VIOLATIONS[label]).replace('"SID"', str(s["id"]))) if not isinstance(VIOLATIONS[label], str) else VIOLATIONS[label]
    ai.responder = lambda r: groq_reply(payload)
    r = p9.c.post("/api/study-plans/generate", headers=h, json={"days": 3, "hours_per_day": 3, "start_date": "2030-03-19" if label == "after the exam" else None})
    assert r.status_code == 502 and r.json()["error"]["code"] == "AI_INVALID_RESPONSE"
    assert (count(p9, StudySession), count(p9, Task)) == (0, 0)
    tc.note(f"Simulated AI answer '{label}' -> HTTP 502 AI_INVALID_RESPONSE: '{r.json()['error']['message']}'; nothing stored (0 sessions, 0 tasks)")


def test_tc09_plan_saved_only_after_approval(p9, tc, ai):
    h = register(p9)
    s = subject(p9, h)
    ai.responder = lambda r: groq_reply(ai_plan(s["id"]))
    gen = p9.c.post("/api/study-plans/generate", headers=h, json={"days": 3, "hours_per_day": 3})
    assert gen.status_code == 200 and gen.json()["generator"] == "ai" and len(gen.json()["sessions"]) == 3
    assert (count(p9, StudySession), count(p9, Task)) == (0, 0) and p9.c.get("/api/study-sessions", headers=h).json() == []
    saved = p9.c.post("/api/study-plans/save", headers=h, json={"sessions": gen.json()["sessions"]})
    assert saved.status_code == 201 and saved.json()["saved"] == 3
    got = p9.c.get("/api/study-sessions", headers=h).json()
    assert [x["topic"] for x in got] == ["Graphs", "Dynamic programming", "Graphs"] and (count(p9, StudySession), count(p9, Task)) == (3, 3)
    tc.note("generate -> 200 with 3 sessions; BEFORE Save: study_sessions=0, tasks=0 and GET /api/study-sessions is empty")
    tc.note("Save -> 201 saved=3; AFTER Save: 3 sessions + 3 tasks stored and retrievable in the correct order")


@pytest.mark.parametrize("scenario", ["not_configured", "invalid_key", "rate_limited", "server_error", "timeout", "unreadable"])
def test_tc10_ai_provider_unavailable(p9, tc, monkeypatch, scenario):
    h = register(p9)
    subject(p9, h)
    mock = {"calls": 0}
    if scenario != "not_configured":
        enable_ai(monkeypatch)

        def respond(request):
            mock["calls"] += 1
            if scenario == "invalid_key":
                return httpx.Response(401, json={})
            if scenario == "rate_limited":
                return httpx.Response(429, headers={"retry-after": "0"}, json={})
            if scenario == "server_error":
                return httpx.Response(503)
            if scenario == "timeout":
                raise httpx.ConnectTimeout("down", request=request)
            return httpx.Response(200, text="<html>gateway</html>")

        from app.services import ai_client
        monkeypatch.setattr(ai_client, "_TRANSPORT", httpx.MockTransport(respond))
    r = p9.c.post("/api/study-plans/generate", headers=h, json={"days": 3, "hours_per_day": 3})
    assert r.status_code in (429, 502, 503) and r.json()["error"]["message"] and "test-key-123" not in r.text
    assert (count(p9, StudySession), count(p9, Task)) == (0, 0)
    fallback = p9.c.post("/api/study-plans/generate", headers=h, json={"days": 2, "hours_per_day": 2, "use_ai": False})
    assert fallback.status_code == 200 and fallback.json()["generator"] == "rule_based"
    tc.note(f"Provider scenario '{scenario}': HTTP {r.status_code} {r.json()['error']['code']} - '{r.json()['error']['message']}' ({mock['calls']} provider call(s)); nothing saved; API key never in the response")
    tc.note("Basic-planner fallback (use_ai=false) still returned 200 with a rule-based timetable")


# =============================== TC-12 / TC-13 tasks & Pomodoro =======================
def test_tc12_task_completion_persistence(p9, tc):
    h = register(p9)
    s = subject(p9, h)
    sess = save(p9, h, item(s["id"], "2030-03-05", "10:00:00", "11:00:00"))[0]
    tid = sess["tasks"][0]["id"]
    r = p9.c.patch(f"/api/tasks/{tid}", headers=h, json={"status": "completed"})
    assert r.status_code == 200 and r.json()["status"] == "completed" and r.json()["completed_at"]
    fresh = p9.c.get("/api/tasks", headers=h).json()
    assert fresh[0]["status"] == "completed" and p9.c.get("/api/study-sessions", headers=h).json()[0]["status"] == "completed"
    with p9.Session() as db:
        row = db.get(Task, tid)
        assert row.status.value == "completed" and row.completed_at is not None
    back = p9.c.patch(f"/api/tasks/{tid}", headers=h, json={"status": "pending"})
    assert back.json()["status"] == "pending" and back.json()["completed_at"] is None
    assert p9.c.patch(f"/api/tasks/{tid}", headers=h, json={"status": "missed"}).status_code == 422
    tc.note("PATCH completed -> 200; a fresh GET /api/tasks and /api/study-sessions show completed; DB row has status 'completed' and completed_at set")
    tc.note("Reverting to pending clears completed_at; setting 'missed' manually is rejected with 422")


def test_tc13_pomodoro_recording(p9, tc):
    h = register(p9)
    s = subject(p9, h)
    tid = save(p9, h, item(s["id"], "2030-03-05", "10:00:00", "11:00:00"))[0]["tasks"][0]["id"]
    for minutes in (25, 25):
        assert p9.c.post("/api/pomodoro", headers=h, json={"duration_minutes": minutes, "task_id": tid, "completed_at": "2030-03-04T09:00:00"}).status_code == 201
    assert p9.c.post("/api/pomodoro", headers=h, json={"session_type": "break", "duration_minutes": 5}).status_code == 201
    hist = p9.c.get("/api/pomodoro", headers=h).json()
    assert hist["total_focus_minutes"] == 50 and hist["completed_focus_sessions"] == 2 and len(hist["records"]) == 3
    with p9.Session() as db:
        rows = db.query(PomodoroSession).all()
        assert sum(r.duration_minutes for r in rows if r.session_type.value == "focus") == 50 and {r.task_id for r in rows} == {tid, None}
    weekly = p9.c.get("/api/analytics/weekly", headers=h).json()
    assert weekly["total_study_minutes"] == 50
    tc.note("2 focus (25 min each) + 1 break (5 min) recorded -> 201 each; history: 2 focus sessions, 50 focus minutes (breaks excluded)")
    tc.note("SQLite pomodoro_sessions has 3 rows linked to the task; weekly analytics total_study_minutes = 50, matching the records")


# =============================== TC-14..16 Rescheduling ===============================
def schedule_snapshot(p9):
    with p9.Session() as db:
        return sorted((s.id, str(s.session_date), str(s.start_time), s.status.value) for s in db.query(StudySession))


def test_tc14_missed_session_rescheduling(p9, tc):
    h = register(p9)
    s = subject(p9, h)
    save(p9, h, item(s["id"], "2030-03-05", "10:00:00", "11:00:00", "Missed topic"))
    save(p9, h, item(s["id"], "2030-03-06", "08:00:00", "09:00:00", "Existing future"))
    p9.clock.set(datetime(2030, 3, 5, 12, 0))
    assert [x["status"] for x in p9.c.get("/api/study-sessions", headers=h, params={"status": "missed"}).json()] == ["missed"]
    before = schedule_snapshot(p9)
    preview = p9.c.post("/api/reschedule", headers=h, json={"dry_run": True}).json()
    assert preview["applied"] is False and len(preview["rescheduled"]) == 1 and schedule_snapshot(p9) == before
    applied = p9.c.post("/api/reschedule", headers=h, json={"days_ahead": 7}).json()
    assert applied["applied"] is True and applied["unscheduled"] == []
    move = applied["rescheduled"][0]
    assert (move["to_date"], move["to_start"]) >= ("2030-03-05", "12:00:00")
    slots = sorted((x["session_date"], x["start_time"], x["end_time"]) for x in applied["timetable"])
    assert all(a[1] >= "08:00:00" and a[2] <= "22:00:00" for a in slots)
    assert all(slots[i][2] <= slots[i + 1][1] or slots[i][0] != slots[i + 1][0] for i in range(len(slots) - 1))
    assert p9.c.get("/api/study-sessions", headers=h, params={"status": "missed"}).json() == []
    tc.note(f"Clock moved past the session: status=missed. Dry-run proposed {move['from_date']} {move['from_start']} -> {move['to_date']} {move['to_start']} and the database was unchanged")
    tc.note("Confirmed run (dry_run=false): session moved to a free future slot inside 08:00-22:00 with no overlaps; no missed sessions remain")


def test_tc15_completed_task_protection(p9, tc):
    h = register(p9)
    s = subject(p9, h)
    done, missed = save(p9, h, item(s["id"], "2030-03-05", "09:00:00", "10:00:00", "Done"), item(s["id"], "2030-03-05", "11:00:00", "12:00:00", "Missed"))
    p9.c.patch(f"/api/tasks/{done['tasks'][0]['id']}", headers=h, json={"status": "completed"})
    p9.clock.set(datetime(2030, 3, 5, 15, 0))
    before = {r[0]: r for r in schedule_snapshot(p9)}
    res = p9.c.post("/api/reschedule", headers=h, json={}).json()
    after = {r[0]: r for r in schedule_snapshot(p9)}
    assert [m["session_id"] for m in res["rescheduled"]] == [missed["id"]]
    assert after[done["id"]] == before[done["id"]] and after[done["id"]][3] == "completed"
    assert after[missed["id"]] != before[missed["id"]]
    tc.note("Two sessions on 5 Mar (one completed, one not); after they passed, rescheduling moved only the incomplete one")
    tc.note("The completed session kept its original date, time and 'completed' status in the database")


def test_tc16_no_available_slot(p9, tc):
    h = register(p9)
    p9.c.patch("/api/auth/me", headers=h, json={"daily_study_hours": 1})
    s = subject(p9, h)
    save(p9, h, item(s["id"], "2030-03-05", "10:00:00", "11:00:00", "Missed"), item(s["id"], "2030-03-05", "15:00:00", "16:00:00", "Fill today"),
         item(s["id"], "2030-03-06", "09:00:00", "10:00:00", "Fill tomorrow"))
    p9.clock.set(datetime(2030, 3, 5, 12, 0))
    before = schedule_snapshot(p9)
    res = p9.c.post("/api/reschedule", headers=h, json={"days_ahead": 1}).json()
    assert res["applied"] is False and res["rescheduled"] == [] and len(res["unscheduled"]) == 1
    assert "daily study limit" in res["unscheduled"][0]["reason"] and "could not be placed" in res["message"]
    after = schedule_snapshot(p9)
    assert [r[:3] for r in after] == [r[:3] for r in before]
    tc.note("Daily limit 1 h with today and tomorrow already full: applied=false, rescheduled=[], 1 unscheduled")
    tc.note(f"Student message: '{res['unscheduled'][0]['reason']}'. No session was created or moved (database snapshot identical)")


# =============================== TC-17 / TC-18 analytics & AI feedback ================
def build_week(p9, h):
    a = subject(p9, h, name="Data Structures")
    b = subject(p9, h, name="Calculus II")
    a1, a2 = save(p9, h, item(a["id"], "2030-03-05", "10:00:00", "11:00:00", "a1"), item(a["id"], "2030-03-06", "10:00:00", "11:00:00", "a2"))
    b1, b2 = save(p9, h, item(b["id"], "2030-03-05", "14:00:00", "15:30:00", "b1"), item(b["id"], "2030-03-07", "10:00:00", "11:00:00", "b2"))
    for t in (a1, b1):
        p9.c.patch(f"/api/tasks/{t['tasks'][0]['id']}", headers=h, json={"status": "completed"})
    p9.c.post("/api/pomodoro", headers=h, json={"duration_minutes": 25, "task_id": a1["tasks"][0]["id"], "completed_at": "2030-03-04T09:30:00"})
    p9.c.post("/api/pomodoro", headers=h, json={"duration_minutes": 40, "completed_at": "2030-03-04T08:00:00"})
    p9.clock.set(datetime(2030, 3, 6, 12, 0))  # a2 is now missed; b2 still pending
    return a, b


def test_tc17_weekly_analytics_accuracy(p9, tc):
    h = register(p9)
    a, b = build_week(p9, h)
    d = p9.c.get("/api/analytics/weekly", headers=h).json()
    # Independent hand calculation: tasks a1,b1 completed; a2 missed; b2 pending -> 2/4 = 50 %.
    # Study time: a1 has a 25 min Pomodoro (counted instead of the 60 min session), b1 has none (90 min session),
    # plus one unlinked 40 min Pomodoro -> 25 + 90 + 40 = 155 min. Monday 25+40 = 65, Tuesday 90.
    assert (d["completed_tasks"], d["pending_tasks"], d["missed_tasks"], d["completion_rate"]) == (2, 1, 1, 50.0)
    assert d["total_study_minutes"] == 155 and d["week_start"] == "2030-03-04"
    by_day = {x["date"]: x["study_minutes"] for x in d["daily"]}
    assert by_day["2030-03-04"] == 65 and by_day["2030-03-05"] == 90 and sum(by_day.values()) == 155
    subs = {x["subject_name"]: x for x in d["subjects"]}
    assert (subs["Data Structures"]["completed"], subs["Data Structures"]["missed"], subs["Data Structures"]["study_minutes"], subs["Data Structures"]["completion_rate"]) == (1, 1, 25, 50.0)
    assert (subs["Calculus II"]["completed"], subs["Calculus II"]["pending"], subs["Calculus II"]["study_minutes"]) == (1, 1, 90)
    with p9.Session() as db:
        row = db.query(WeeklyProgress).one()
        assert (row.total_study_minutes, row.completed_tasks, row.pending_tasks, row.missed_tasks, row.completion_rate) == (155, 2, 1, 1, 50.0)
    tc.note("Hand-calculated expectation: completed 2, pending 1, missed 1, rate 50.0 %, study time 155 min (Mon 65, Tue 90)")
    tc.note("API returned exactly these values; subject-wise: Data Structures 1/2 done, 25 min; Calculus II 1/2 done, 90 min; the weekly_progress row stores the same numbers")


def report():
    return {"weekly_summary": "You completed two of four planned tasks this week.", "productivity_analysis": "Your study time is concentrated early in the week with a gap midweek.",
            "strengths": ["You finished both sessions on Tuesday."], "improvement_areas": ["One session was missed on Wednesday."],
            "subject_feedback": [{"subject_name": "Data Structures", "feedback": "Revisit the missed graph session soon."}],
            "recommendations": ["Reschedule the missed session.", "Keep one free slot each day."]}


def test_tc18_weekly_ai_feedback(p9, tc, ai):
    h = register(p9)
    build_week(p9, h)
    ai.responder = lambda r: groq_reply(report())
    r = p9.c.get("/api/feedback/weekly", headers=h)
    assert r.status_code == 200 and r.json()["report"]["recommendations"] and r.json()["stale"] is False
    sent = ai.prompt()
    assert '\\"completed_tasks\\":2' in sent and '\\"missed_tasks\\":1' in sent and '\\"total_study_minutes\\":155' in sent
    assert "Data Structures" in sent and "student.a@example.com" not in sent and "Student A" not in sent
    with p9.Session() as db:
        stored = json.loads(db.query(WeeklyProgress).one().ai_feedback)
        assert stored["report"]["weekly_summary"] == report()["weekly_summary"]
    again = p9.c.get("/api/feedback/weekly", headers=h)
    assert again.json()["report"] == r.json()["report"] and len(ai.calls) == 1
    tc.note("Simulated provider. The prompt sent to the AI contained the real figures (2 completed, 1 missed, 155 min, subject names) and no name or email")
    tc.note("Report validated, stored in weekly_progress.ai_feedback, and a second GET returned it without a new AI request (1 provider call in total)")


# =============================== TC-19 isolation ======================================
def test_tc19_student_data_isolation(p9, tc, ai):
    a, b = register(p9, "a@example.com", "Student A"), register(p9, "b@example.com", "Student B")
    s = subject(p9, a)
    exam_id = p9.c.get("/api/exams", headers=a).json()[0]["id"]
    sess = save(p9, a, item(s["id"], "2030-03-05", "10:00:00", "11:00:00"))[0]
    tid = sess["tasks"][0]["id"]
    p9.c.post("/api/pomodoro", headers=a, json={"duration_minutes": 25, "task_id": tid})
    forbidden = {
        "PUT subject": p9.c.put(f"/api/subjects/{s['id']}", headers=b, json={"name": "Hacked"}),
        "DELETE subject": p9.c.delete(f"/api/subjects/{s['id']}", headers=b),
        "PUT exam": p9.c.put(f"/api/exams/{exam_id}", headers=b, json={"title": "Hacked"}),
        "DELETE exam": p9.c.delete(f"/api/exams/{exam_id}", headers=b),
        "POST exam on A's subject": p9.c.post("/api/exams", headers=b, json={"subject_id": s["id"], "exam_date": "2030-03-12"}),
        "PATCH task": p9.c.patch(f"/api/tasks/{tid}", headers=b, json={"status": "completed"}),
        "POST task on A's subject": p9.c.post("/api/tasks", headers=b, json={"subject_id": s["id"], "title": "x"}),
        "POST pomodoro on A's task": p9.c.post("/api/pomodoro", headers=b, json={"duration_minutes": 25, "task_id": tid}),
        "POST save plan on A's subject": p9.c.post("/api/study-plans/save", headers=b, json={"sessions": [item(s["id"], "2030-03-06", "10:00:00", "11:00:00")]}),
        "POST generate with A's subject": p9.c.post("/api/study-plans/generate", headers=b, json={"subject_ids": [s["id"]], "use_ai": False}),
    }
    for name, res in forbidden.items():
        assert res.status_code == 403, (name, res.status_code, res.text)
    for path in ("/api/subjects", "/api/exams", "/api/tasks", "/api/study-sessions"):
        assert p9.c.get(path, headers=b).json() == [], path
    assert p9.c.get("/api/pomodoro", headers=b).json()["records"] == []
    assert p9.c.get("/api/analytics/weekly", headers=b).json()["total_study_minutes"] == 0
    assert p9.c.get("/api/subjects", headers=a).json()[0]["name"] == "Data Structures"
    assert p9.c.get("/api/tasks", headers=a).json()[0]["status"] == "pending"
    tc.note("Student B tried 10 write operations on Student A's subject, exam, task, Pomodoro and plan data: all returned HTTP 403")
    tc.note("Student B's lists of subjects, exams, tasks, sessions, Pomodoro and analytics are empty; Student A's data is unchanged")


# =============================== Security (9.9) =======================================
def forge(secret, **claims):
    return jwt.encode(claims, secret, algorithm="HS256")


def test_sec01_token_attacks_are_rejected(p9, tc):
    h = register(p9)
    uid = p9.c.get("/api/auth/me", headers=h).json()["id"]
    secret = get_settings().secret_key
    now = datetime.now(timezone.utc)
    expired = forge(secret, sub=str(uid), exp=now - timedelta(minutes=1))
    wrong_key = forge("another-secret-key-that-is-long-enough-123", sub=str(uid), exp=now + timedelta(hours=1))
    none_alg = "eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0." + __import__("base64").urlsafe_b64encode(json.dumps({"sub": str(uid), "exp": 9999999999}).encode()).decode().rstrip("=") + "."
    ghost = forge(secret, sub="9999", exp=now + timedelta(hours=1))
    results = {}
    for name, token in {"expired": expired, "wrong signature key": wrong_key, "alg=none": none_alg, "user does not exist": ghost, "garbage": "abc.def.ghi"}.items():
        r = p9.c.get("/api/subjects", headers=H(token))
        assert r.status_code == 401, (name, r.status_code)
        results[name] = r.status_code
    assert p9.c.get("/api/subjects", headers={"Authorization": "Basic abc"}).status_code == 401
    assert p9.c.get("/api/subjects", headers=h).status_code == 200
    tc.note(f"Forged/expired tokens all rejected with 401: {results}; the genuine token still works (200)")


def test_sec02_injection_and_xss_payloads_are_treated_as_data(p9, tc):
    h = register(p9)
    login = p9.c.post("/api/auth/login", json={"email": "x@example.com", "password": "' OR '1'='1"})
    assert login.status_code == 401
    assert p9.c.post("/api/auth/login", json={"email": "' OR 1=1 --@example.com", "password": "x"}).status_code in (401, 422)
    xss = '<img src=x onerror=alert(1)>"; DROP TABLE subjects; --'
    r = p9.c.post("/api/subjects", headers=h, json={"name": xss, "weak_topics": "<script>alert(1)</script>", "hours_per_week": 5})
    assert r.status_code == 201 and r.json()["name"] == xss
    assert p9.c.get("/api/subjects", headers=h).json()[0]["weak_topics"] == "<script>alert(1)</script>"
    assert p9.c.get("/api/tasks", headers=h, params={"status": "' OR 1=1 --"}).status_code == 422
    with p9.Session() as db:
        assert db.execute(text("select count(*) from subjects")).scalar() == 1
    tc.note("SQL-injection strings in login/query parameters -> 401/422; tables intact (subjects table still exists with 1 row)")
    tc.note("HTML/script text in subject fields is stored and returned verbatim as plain data (React renders it as text; see UI test)")


def test_sec03_secrets_and_logs(p9, tc, ai, caplog):
    caplog.set_level("DEBUG")
    h = register(p9)
    p9.c.post("/api/auth/login", json={"email": "student.a@example.com", "password": "Secret123"})
    p9.c.post("/api/auth/login", json={"email": "student.a@example.com", "password": "BadPassword1"})
    s = subject(p9, h)
    ai.responder = lambda r: httpx.Response(500)
    p9.c.post("/api/study-plans/generate", headers=h, json={"days": 3})
    logs = caplog.text
    for secret in ("Secret123", "BadPassword1", "test-key-123", h["Authorization"].split()[1]):
        assert secret not in logs, secret
    spec = p9.c.get("/openapi.json").text
    assert "test-key-123" not in spec and "AI_API_KEY" not in spec
    assert not any("test-key-123" in v for r in ai.calls for v in [str(r.url)])
    tc.note("Across registration, 2 logins (one failed), subject creation and a failing AI call, the server logs contained no password, JWT or AI key")
    tc.note("The OpenAPI spec exposes no secret; the AI key was only ever sent in the Authorization header to the provider, never in a URL")


def test_sec04_cors_only_allows_the_frontend_origin(p9, tc):
    ok = p9.c.options("/api/subjects", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"})
    evil = p9.c.options("/api/subjects", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in evil.headers
    tc.note("Preflight from http://localhost:5173 is allowed; from http://evil.example no Access-Control-Allow-Origin header is returned")


# =============================== Database consistency (9.8) ===========================
def test_db01_constraints_and_foreign_keys(p9, tc):
    h = register(p9)
    s = subject(p9, h)
    with p9.Session() as db:
        uid = db.query(User).one().id
        for bad, label in [
            (Task(user_id=uid, subject_id=9999, title="orphan"), "task with unknown subject"),
            (Exam(user_id=uid, subject_id=9999, exam_date=datetime(2030, 1, 1).date()), "exam with unknown subject"),
            (User(name="Dup", email="student.a@example.com", hashed_password="x"), "duplicate email"),
            (Subject(user_id=uid, name="Data Structures", weak_topics="", hours_per_week=1), "duplicate subject name per student"),
        ]:
            db.add(bad)
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
            tc.note(f"{label}: rejected by SQLite (IntegrityError)")
        assert db.execute(text("PRAGMA foreign_keys")).scalar() == 1
        with pytest.raises(IntegrityError):
            db.execute(text("insert into study_sessions (user_id, subject_id, topic, session_date, start_time, end_time, status) values (:u, :s, 'x', '2030-03-05', '11:00:00', '10:00:00', 'scheduled')"), {"u": uid, "s": s["id"]})
            db.commit()
        db.rollback()
        tc.note("study session with end_time before start_time: rejected by the CHECK constraint")


def test_db02_failed_save_leaves_no_partial_data(p9, tc, monkeypatch):
    h = register(p9)
    s = subject(p9, h)
    import app.services.planning_service as planning
    real_task = planning.Task
    made = {"n": 0}

    def flaky(*args, **kwargs):
        made["n"] += 1
        if made["n"] == 3:
            raise RuntimeError("simulated failure while creating the 3rd task")
        return real_task(*args, **kwargs)

    items = [item(s["id"], f"2030-03-0{d}", "10:00:00", "11:00:00", f"t{d}") for d in (5, 6, 7, 8)]
    with monkeypatch.context() as m:
        m.setattr(planning, "Task", flaky)
        r = p9.c.post("/api/study-plans/save", headers=h, json={"sessions": items})
    assert r.status_code == 500 and r.json()["error"]["code"] == "INTERNAL_ERROR" and "simulated" not in r.text
    assert (count(p9, StudySession), count(p9, Task)) == (0, 0)
    ok = p9.c.post("/api/study-plans/save", headers=h, json={"sessions": items})
    assert ok.status_code == 201 and (count(p9, StudySession), count(p9, Task)) == (4, 4)
    tc.note("A failure while saving the 3rd of 4 sessions returned a generic HTTP 500 (internal detail hidden) and left 0 sessions / 0 tasks (no partial data)")
    tc.note("The same request succeeded right afterwards: 4 sessions + 4 tasks stored")


def test_db03_batch_with_one_conflict_saves_nothing(p9, tc):
    h = register(p9)
    s = subject(p9, h)
    save(p9, h, item(s["id"], "2030-03-06", "10:00:00", "11:00:00", "existing"))
    r = p9.c.post("/api/study-plans/save", headers=h, json={"sessions": [item(s["id"], "2030-03-05", "10:00:00", "11:00:00", "ok"), item(s["id"], "2030-03-06", "10:30:00", "11:30:00", "clash")]})
    assert r.status_code == 409 and r.json()["error"]["code"] == "SCHEDULE_CONFLICT"
    assert count(p9, StudySession) == 1
    tc.note("Batch of 2 sessions where the second overlaps an existing one -> 409 SCHEDULE_CONFLICT; the valid first session was not saved either (still 1 session in the database)")


def test_db04_deleting_data_keeps_analytics_consistent(p9, tc):
    h = register(p9)
    a, b = build_week(p9, h)
    before = p9.c.get("/api/analytics/weekly", headers=h).json()
    p9.c.delete(f"/api/subjects/{b['id']}", headers=h)
    after = p9.c.get("/api/analytics/weekly", headers=h).json()
    assert before["completed_tasks"] == 2 and after["completed_tasks"] == 1 and after["pending_tasks"] == 0
    assert [x["subject_name"] for x in after["subjects"]] == ["Data Structures"] and after["total_study_minutes"] == 65
    tc.note("After deleting Calculus II: completed 2->1, pending 1->0, study time 155->65 min, only Data Structures remains in subject progress")
