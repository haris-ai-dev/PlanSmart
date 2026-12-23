from datetime import datetime


def generate(client, auth, **overrides):
    body = {"hours_per_day": 2, "days": 3, "priority": "exam", "use_ai": False, **overrides}
    return client.post("/api/study-plans/generate", headers=auth, json=body)


def test_generate_requires_subjects(client, auth):
    res = generate(client, auth)
    assert res.status_code == 422 and res.json()["error"]["code"] == "NO_SUBJECTS"


def test_generate_builds_conflict_free_timetable(client, auth, subject):
    res = generate(client, auth)
    assert res.status_code == 200
    body = res.json()
    assert body["generator"] == "rule_based" and len(body["sessions"]) == 6 and body["total_hours"] == 6.0
    seen = set()
    for s in body["sessions"]:
        key = (s["session_date"], s["start_time"])
        assert key not in seen and s["subject_id"] == subject["id"]
        seen.add(key)
    assert body["sessions"][0]["topic"] in {"Graphs", "Dynamic programming"}


def test_save_plan_creates_sessions_and_tasks_then_rejects_overlap(client, auth, subject):
    plan = generate(client, auth).json()["sessions"]
    saved = client.post("/api/study-plans/save", headers=auth, json={"sessions": plan})
    assert saved.status_code == 201 and saved.json()["saved"] == 6
    assert all(len(s["tasks"]) == 1 for s in saved.json()["sessions"])
    assert len(client.get("/api/study-sessions", headers=auth).json()) == 6
    assert len(client.get("/api/tasks", headers=auth).json()) == 6
    again = client.post("/api/study-plans/save", headers=auth, json={"sessions": plan})
    assert again.status_code == 409 and again.json()["error"]["code"] == "SCHEDULE_CONFLICT"


def test_regenerating_avoids_existing_sessions(client, auth, subject):
    first = generate(client, auth, days=1, hours_per_day=1).json()["sessions"]
    client.post("/api/study-plans/save", headers=auth, json={"sessions": first})
    second = generate(client, auth, days=1, hours_per_day=2).json()["sessions"]
    assert len(second) == 1 and second[0]["start_time"] != first[0]["start_time"]


def test_no_available_hours_returns_business_error(client, auth, subject, fake_clock):
    fake_clock.set(datetime(2030, 3, 4, 23, 30))
    res = client.post("/api/study-plans/generate", headers=auth, json={"hours_per_day": 1, "days": 1, "start_date": "2030-03-04", "use_ai": False})
    assert res.status_code == 422 and res.json()["error"]["code"] == "NO_AVAILABLE_STUDY_HOURS"


def test_ai_generation_reports_missing_configuration(client, auth, subject):
    res = generate(client, auth, use_ai=True)
    assert res.status_code == 503
    assert res.json()["error"]["code"] == "AI_NOT_CONFIGURED"


def test_save_rejects_past_sessions_and_foreign_subjects(client, auth, other_auth, subject):
    item = {"subject_id": subject["id"], "topic": "Graphs", "session_date": "2030-03-01", "start_time": "10:00:00", "end_time": "11:00:00"}
    assert client.post("/api/study-plans/save", headers=auth, json={"sessions": [item]}).json()["error"]["code"] == "SESSION_IN_PAST"
    item["session_date"] = "2030-03-06"
    assert client.post("/api/study-plans/save", headers=other_auth, json={"sessions": [item]}).status_code == 403
    item["end_time"] = "09:00:00"
    assert client.post("/api/study-plans/save", headers=auth, json={"sessions": [item]}).status_code == 422


def test_task_status_updates_sync_session(client, auth, subject):
    plan = generate(client, auth, days=1, hours_per_day=1).json()["sessions"]
    saved = client.post("/api/study-plans/save", headers=auth, json={"sessions": plan}).json()["sessions"][0]
    task_id = saved["tasks"][0]["id"]
    done = client.patch(f"/api/tasks/{task_id}", headers=auth, json={"status": "completed"})
    assert done.status_code == 200 and done.json()["status"] == "completed" and done.json()["completed_at"]
    assert client.get("/api/study-sessions", headers=auth).json()[0]["status"] == "completed"
    client.patch(f"/api/tasks/{task_id}", headers=auth, json={"status": "pending"})
    assert client.get("/api/study-sessions", headers=auth).json()[0]["status"] == "scheduled"
    assert client.patch(f"/api/tasks/{task_id}", headers=auth, json={"status": "missed"}).status_code == 422


def test_manual_task_creation_and_filters(client, auth, subject):
    res = client.post("/api/tasks", headers=auth, json={"subject_id": subject["id"], "title": "Read chapter 4", "due_date": "2030-03-08"})
    assert res.status_code == 201 and res.json()["status"] == "pending"
    assert len(client.get("/api/tasks", headers=auth, params={"status": "pending"}).json()) == 1
    assert client.get("/api/tasks", headers=auth, params={"status": "completed"}).json() == []
