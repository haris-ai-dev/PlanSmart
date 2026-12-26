"""Note: SQLAlchemy stores enum NAMES (SCHEDULED, PENDING, ...) in SQLite, so test rows must use them.

Test-data helper for Phase 9 UI tests: inserts clearly identified test records directly into SQLite.

Usage: python p9_seed.py <db_file> <student_email> <missed|feedback>
"""
import json
import sqlite3
import sys
from datetime import date, datetime, timedelta, timezone

db, email, mode = sys.argv[1:4]
con = sqlite3.connect(db)
uid = con.execute("select id from users where email=?", (email,)).fetchone()[0]
sid = con.execute("select id from subjects where user_id=? order by id limit 1", (uid,)).fetchone()[0]
yesterday = (date.today() - timedelta(days=1)).isoformat()

if mode == "missed":
    for topic, start, end, status, task_status in [("P9 missed topic", "10:00:00", "11:00:00", "SCHEDULED", "PENDING"),
                                                   ("P9 completed topic", "13:00:00", "14:00:00", "COMPLETED", "COMPLETED")]:
        cur = con.execute("insert into study_sessions (user_id, subject_id, topic, session_date, start_time, end_time, status) values (?,?,?,?,?,?,?)",
                          (uid, sid, topic, yesterday, start, end, status))
        con.execute("insert into tasks (user_id, subject_id, session_id, title, due_date, status, created_at) values (?,?,?,?,?,?,?)",
                    (uid, sid, cur.lastrowid, topic, yesterday, task_status, datetime.now(timezone.utc).replace(tzinfo=None).isoformat(sep=" ")))
elif mode == "feedback":
    week_start = date.today() - timedelta(days=date.today().weekday())
    xss = "<img src=x onerror=\"window.__p9_xss=1\"> <script>window.__p9_xss=1</script>"
    report = {"weekly_summary": f"{xss} You studied consistently this week.", "productivity_analysis": "Your study time is spread over several days with one gap.",
              "strengths": ["Steady progress on Data Structures."], "improvement_areas": ["Plan a catch-up session for missed topics."],
              "subject_feedback": [], "recommendations": ["Reschedule missed sessions.", "Keep one free slot every day."]}
    meta = {"generated_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(), "provider": "groq", "model": "test-model",
            "stats": {"total_study_minutes": -1, "completed_tasks": -1, "pending_tasks": -1, "missed_tasks": -1}}
    con.execute("insert or replace into weekly_progress (user_id, week_start, total_study_minutes, completed_tasks, pending_tasks, missed_tasks, completion_rate, ai_feedback, updated_at) values (?,?,?,?,?,?,?,?,?)",
                (uid, week_start.isoformat(), 0, 0, 0, 0, 0.0, json.dumps({"report": report, "meta": meta}), datetime.now(timezone.utc).replace(tzinfo=None).isoformat(sep=" ")))
con.commit()
print("seeded", mode)
