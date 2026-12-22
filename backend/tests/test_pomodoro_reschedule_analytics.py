from datetime import datetime

from tests.conftest import make_user


def save_one(client, auth, subject, day="2030-03-05", start="10:00:00", end="11:00:00", topic="Graphs"):
    item = {"subject_id": subject["id"], "topic": topic, "session_date": day, "start_time": start, "end_time": end}
    res = client.post("/api/study-plans/save", headers=auth, json={"sessions": [item]})
    assert res.status_code == 201, res.text
    return res.json()["sessions"][0]


def test_pomodoro_records_and_totals(client, auth, subject):
    session = save_one(client, auth, subject)
    task_id = session["tasks"][0]["id"]
    for minutes in (25, 25):
        res = client.post("/api/pomodoro", headers=auth, json={"duration_minutes": minutes, "task_id": task_id})
        assert res.status_code == 201
    client.post("/api/pomodoro", headers=auth, json={"session_type": "break", "duration_minutes": 5})
    history = client.get("/api/pomodoro", headers=auth).json()
    assert history["total_focus_minutes"] == 50 and history["completed_focus_sessions"] == 2 and len(history["records"]) == 3


def test_pomodoro_validation_and_ownership(client, auth, other_auth, subject):
    task_id = save_one(client, auth, subject)["tasks"][0]["id"]
    assert client.post("/api/pomodoro", headers=auth, json={"duration_minutes": 0}).status_code == 422
    assert client.post("/api/pomodoro", headers=other_auth, json={"duration_minutes": 25, "task_id": task_id}).status_code == 403
    future = client.post("/api/pomodoro", headers=auth, json={"duration_minutes": 25, "completed_at": "2031-01-01T10:00:00"})
    assert future.json()["error"]["code"] == "FUTURE_SESSION"


def test_overdue_sessions_become_missed(client, auth, subject, fake_clock):
    save_one(client, auth, subject)
    fake_clock.set(datetime(2030, 3, 5, 12, 0))
    session = client.get("/api/study-sessions", headers=auth).json()[0]
    assert session["status"] == "missed" and session["tasks"][0]["status"] == "missed"


def test_rescheduling_moves_missed_without_conflicts(client, auth, subject, fake_clock):
    save_one(client, auth, subject, day="2030-03-05", start="10:00:00", end="11:00:00", topic="Missed topic")
    save_one(client, auth, subject, day="2030-03-06", start="16:00:00", end="17:00:00", topic="Future topic")
    fake_clock.set(datetime(2030, 3, 5, 12, 0))
    preview = client.post("/api/reschedule", headers=auth, json={"dry_run": True}).json()
    assert preview["applied"] is False and len(preview["rescheduled"]) == 1
    assert client.get("/api/study-sessions", headers=auth, params={"status": "missed"}).json()

    res = client.post("/api/reschedule", headers=auth, json={"days_ahead": 7}).json()
    assert res["applied"] is True and len(res["rescheduled"]) == 1 and res["unscheduled"] == []
    moved = res["rescheduled"][0]
    assert (moved["to_date"], moved["to_start"]) >= ("2030-03-05", "12:00:00")
    slots = [(s["session_date"], s["start_time"]) for s in res["timetable"]]
    assert len(slots) == len(set(slots)) == 2
    assert client.get("/api/study-sessions", headers=auth, params={"status": "missed"}).json() == []
    assert client.post("/api/reschedule", headers=auth).json()["message"] == "You have no missed sessions to reschedule."


def test_rescheduling_never_moves_completed_work(client, auth, subject, fake_clock):
    session = save_one(client, auth, subject)
    client.patch(f"/api/tasks/{session['tasks'][0]['id']}", headers=auth, json={"status": "completed"})
    fake_clock.set(datetime(2030, 3, 6, 9, 0))
    res = client.post("/api/reschedule", headers=auth).json()
    assert res["rescheduled"] == [] and res["message"] == "You have no missed sessions to reschedule."


def test_rescheduling_reports_when_no_slot_exists(client, auth, subject, fake_clock):
    client.patch("/api/auth/me", headers=auth, json={"daily_study_hours": 1})
    save_one(client, auth, subject, day="2030-03-05", start="10:00:00", end="11:00:00", topic="Missed topic")
    save_one(client, auth, subject, day="2030-03-05", start="15:00:00", end="16:00:00", topic="Filler today")
    save_one(client, auth, subject, day="2030-03-06", start="09:00:00", end="10:00:00", topic="Filler tomorrow")
    fake_clock.set(datetime(2030, 3, 5, 12, 0))
    res = client.post("/api/reschedule", headers=auth, json={"days_ahead": 1}).json()
    assert res["applied"] is False and res["rescheduled"] == []
    assert len(res["unscheduled"]) == 1 and "daily study limit" in res["unscheduled"][0]["reason"]
    assert "could not be placed" in res["message"]
    assert client.get("/api/study-sessions", headers=auth, params={"status": "missed"}).json()


def test_weekly_analytics_calculations(client, auth, subject):
    first = save_one(client, auth, subject, day="2030-03-05", start="10:00:00", end="11:00:00", topic="A")
    save_one(client, auth, subject, day="2030-03-06", start="10:00:00", end="11:00:00", topic="B")
    client.patch(f"/api/tasks/{first['tasks'][0]['id']}", headers=auth, json={"status": "completed"})
    data = client.get("/api/analytics/weekly", headers=auth).json()
    assert data["week_start"] == "2030-03-04" and data["week_end"] == "2030-03-10"
    assert (data["completed_tasks"], data["pending_tasks"], data["missed_tasks"]) == (1, 1, 0)
    assert data["completion_rate"] == 50.0 and data["total_study_minutes"] == 60
    tue = next(d for d in data["daily"] if d["date"] == "2030-03-05")
    assert tue["study_minutes"] == 60 and tue["completed_tasks"] == 1 and len(data["daily"]) == 7
    assert data["subjects"][0]["total"] == 2 and data["subjects"][0]["completion_rate"] == 50.0


def test_pomodoro_time_is_not_double_counted(client, auth, subject):
    session = save_one(client, auth, subject)
    task_id = session["tasks"][0]["id"]
    client.post("/api/pomodoro", headers=auth, json={"duration_minutes": 25, "task_id": task_id, "completed_at": "2030-03-04T09:30:00"})
    client.patch(f"/api/tasks/{task_id}", headers=auth, json={"status": "completed"})
    assert client.get("/api/analytics/weekly", headers=auth).json()["total_study_minutes"] == 25


def test_weekly_feedback_is_ai_ready_and_isolated(client, auth, other_auth, subject):
    save_one(client, auth, subject)
    fb = client.get("/api/feedback/weekly", headers=auth).json()
    assert fb["status"] == "pending_ai_integration" and fb["feedback"] is None and fb["ai_available"] is False
    assert fb["summary"]["pending_tasks"] == 1
    other = client.get("/api/feedback/weekly", headers=other_auth).json()
    assert other["summary"]["pending_tasks"] == 0


def test_error_format_and_health(client):
    assert client.get("/api/health").json()["database"] == "SQLite connected"
    missing = client.get("/api/nope")
    assert missing.status_code == 404 and missing.json()["error"]["code"] == "NOT_FOUND"
    assert client.get("/api/subjects").status_code == 401
