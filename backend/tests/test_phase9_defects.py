"""Regression tests for defects found during Phase 9 testing (see the defect log)."""
from datetime import datetime

from tests.test_phase9_cases import H, item, p9, register, save, subject  # noqa: F401
from tests.conftest import groq_reply


def test_d03_reschedule_never_places_a_session_after_the_exam(p9, tc):
    h = register(p9)
    s = subject(p9, h, exam="2030-03-06")
    save(p9, h, item(s["id"], "2030-03-05", "10:00:00", "11:00:00", "Missed"))
    p9.clock.set(datetime(2030, 3, 5, 22, 30))  # no room left today
    res = p9.c.post("/api/reschedule", headers=h, json={"days_ahead": 10, "dry_run": True}).json()
    assert [m["to_date"] for m in res["rescheduled"]] == ["2030-03-06"]  # on exam day, never after it
    tc.note("Exam on 6 Mar, session missed on 5 Mar evening: proposed slot 6 Mar (not after the exam)")


def test_d03_reschedule_reports_when_only_slots_after_the_exam_exist(p9, tc):
    h = register(p9)
    p9.c.patch("/api/auth/me", headers=h, json={"daily_study_hours": 1})
    s = subject(p9, h, exam="2030-03-06")
    save(p9, h, item(s["id"], "2030-03-05", "10:00:00", "11:00:00", "Missed"), item(s["id"], "2030-03-06", "09:00:00", "10:00:00", "Fill"))
    p9.clock.set(datetime(2030, 3, 5, 22, 30))
    res = p9.c.post("/api/reschedule", headers=h, json={"days_ahead": 10}).json()
    assert res["rescheduled"] == [] and "before your Data Structures exam on 06 Mar" in res["unscheduled"][0]["reason"]
    tc.note(f"Reason shown to the student: {res['unscheduled'][0]['reason']}")


def test_d03_reschedule_skips_sessions_of_finished_exams(p9, tc):
    h = register(p9)
    s = subject(p9, h, exam="2030-03-06")
    save(p9, h, item(s["id"], "2030-03-05", "10:00:00", "11:00:00", "Missed"))
    p9.clock.set(datetime(2030, 3, 8, 9, 0))
    res = p9.c.post("/api/reschedule", headers=h, json={"days_ahead": 5}).json()
    assert res["applied"] is False and "has already taken place" in res["unscheduled"][0]["reason"]
    assert p9.c.get("/api/study-sessions", headers=h).json()[0]["session_date"] == "2030-03-05"
    tc.note(res["unscheduled"][0]["reason"])


def test_d04_clear_errors_when_exams_are_before_the_plan(p9, tc, ai):
    h = register(p9)
    subject(p9, h, exam="2030-03-05")
    ai.responder = lambda r: groq_reply({})
    for use_ai in (False, True):
        r = p9.c.post("/api/study-plans/generate", headers=h, json={"use_ai": use_ai, "start_date": "2030-03-10", "days": 3})
        assert r.status_code == 422 and r.json()["error"]["code"] == "EXAMS_BEFORE_PLAN_START"
    assert ai.calls == []  # no AI request is wasted on an impossible plan
    tc.note("Plan starting after the only exam -> 422 EXAMS_BEFORE_PLAN_START (basic and AI), 0 AI calls")


def test_d04_finished_subjects_are_skipped_with_a_warning(p9, tc):
    h = register(p9)
    old = subject(p9, h, name="Old Subject", exam="2030-03-05")
    live = subject(p9, h, name="Live Subject", exam="2030-03-30")
    p9.clock.set(datetime(2030, 3, 8, 9, 0))
    r = p9.c.post("/api/study-plans/generate", headers=h, json={"use_ai": False, "days": 2, "hours_per_day": 2})
    assert r.status_code == 200 and {x["subject_id"] for x in r.json()["sessions"]} == {live["id"]}
    assert any("Old Subject was skipped" in w for w in r.json()["warnings"])
    only = p9.c.post("/api/study-plans/generate", headers=h, json={"use_ai": False, "subject_ids": [old["id"]]})
    assert only.status_code == 422 and only.json()["error"]["code"] == "EXAMS_OVER"
    tc.note("Subject whose exam is over is skipped (warning shown); selecting only finished subjects -> 422 EXAMS_OVER")


def test_d06_placeholder_secret_key_triggers_a_startup_warning(monkeypatch, tc):
    from app.config import Settings, insecure_secret_warning
    assert "SECRET_KEY" in insecure_secret_warning(Settings(secret_key="change-this-to-a-long-random-value-of-at-least-32-characters"))
    assert "SECRET_KEY" in insecure_secret_warning(Settings(secret_key="short"))
    assert insecure_secret_warning(Settings(secret_key="x7Qm2LpV9sKd4RaTn8WzY1uBc6HeJf3G0")) is None
    tc.note("Placeholder/short SECRET_KEY -> warning text; a long random key -> no warning")
