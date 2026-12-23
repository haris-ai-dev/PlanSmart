"""AI orchestration: prompt input building, usage limits, response parsing and validation.

Rule: nothing returned by the AI is trusted. Every timetable is re-checked against the
student's real data and scheduling constraints, and every report against its schema.
"""
import json
import re
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from pydantic import ValidationError

from app.core import clock
from app.core.exceptions import AIInvalidResponseError, AIRateLimitedError
from app.config import get_settings
from app.models import Subject
from app.schemas.ai import AIFeedbackReport, AITimetableOutput
from app.schemas.analytics import WeeklyAnalytics
from app.schemas.planning import PlannedSession
from app.services import ai_prompts as prompts
from app.services.ai_client import AIProvider, ai_is_configured, get_ai_provider  # noqa: F401
from app.services.common import from_min, to_min
from app.services.slots import has_conflict

MIN_SESSION, MAX_SESSION = 15, 180

# ---- Usage control (protects the free API quota) -------------------------------
_usage: dict[int, deque] = defaultdict(deque)


def _prune(user_id: int) -> deque:
    q, cutoff = _usage[user_id], clock.now() - timedelta(hours=1)
    while q and q[0] <= cutoff:
        q.popleft()
    return q


def consume_quota(user_id: int) -> None:
    q = _prune(user_id)
    limit = get_settings().ai_max_requests_per_hour
    if len(q) >= limit:
        wait = int((q[0] + timedelta(hours=1) - clock.now()).total_seconds()) + 1
        raise AIRateLimitedError("You have reached the hourly AI request limit. Please try again later.",
                                 retry_after=max(wait, 1), code="AI_QUOTA_EXCEEDED")
    q.append(clock.now())


def usage_for(user_id: int) -> int:
    return len(_prune(user_id))


def reset_usage() -> None:
    _usage.clear()


# ---- Parsing ---------------------------------------------------------------------
def parse_json_object(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    for candidate in (cleaned, cleaned[cleaned.find("{"): cleaned.rfind("}") + 1]):
        try:
            data = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(data, dict):
            return data
    raise AIInvalidResponseError("The AI response was not valid structured data. Please try generating again.")


def _schema_error(exc: ValidationError, what: str) -> AIInvalidResponseError:
    details = [{"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]} for e in exc.errors()[:5]]
    return AIInvalidResponseError(f"The AI {what} was incomplete or malformed. Please try generating again.", details=details)


# ---- Timetable ----------------------------------------------------------------------
@dataclass
class TimetableContext:
    subjects: dict[int, Subject]
    busy: dict
    load: dict
    start: date
    end: date
    hours_per_day: int
    window: tuple[int, int]
    now: datetime


def build_timetable_input(ctx: TimetableContext, ordered: list[Subject], priority: str,
                          session_minutes: int, break_minutes: int) -> dict:
    cfg = get_settings()
    return {
        "today": clock.today().isoformat(),
        "plan_start": ctx.start.isoformat(),
        "plan_end": ctx.end.isoformat(),
        "hours_per_day": ctx.hours_per_day,
        "priority_mode": priority,
        "preferred_session_minutes": session_minutes,
        "preferred_break_minutes": break_minutes,
        "study_window": {"start": cfg.study_day_start, "end": cfg.study_day_end},
        "subjects": [
            {
                "subject_id": s.id,
                "name": prompts.clean_text(s.name),
                "exam_date": s.exam_date.isoformat() if s.exam_date else None,
                "days_until_exam": (s.exam_date - clock.today()).days if s.exam_date else None,
                "weak_topics": [prompts.clean_text(t, 80) for t in s.topic_list[:10]],
                "weekly_hours_goal": s.hours_per_week,
            }
            for s in ordered
        ],
        "busy_slots": [
            {"date": d.isoformat(), "start": from_min(a).strftime("%H:%M"), "end": from_min(b).strftime("%H:%M")}
            for d, slots in sorted(ctx.busy.items()) for a, b in sorted(slots)
        ],
    }


def request_timetable(provider: AIProvider, payload: dict) -> AITimetableOutput:
    raw = provider.complete_json(prompts.TIMETABLE_SYSTEM, prompts.timetable_user_prompt(payload), purpose="timetable")
    try:
        return AITimetableOutput.model_validate(parse_json_object(raw))
    except ValidationError as exc:
        raise _schema_error(exc, "timetable")


def validate_timetable(out: AITimetableOutput, ctx: TimetableContext) -> list[PlannedSession]:
    """Independent backend checks. Any violation rejects the whole timetable."""
    problems: list[dict] = []
    busy = {d: list(v) for d, v in ctx.busy.items()}
    ai_minutes: dict[date, int] = defaultdict(int)
    ws, we = ctx.window
    result: list[PlannedSession] = []

    for n, s in enumerate(sorted(out.sessions, key=lambda x: (x.session_date, x.start_time)), start=1):
        def bad(msg: str):
            problems.append({"session": n, "topic": s.topic, "problem": msg})

        subject = ctx.subjects.get(s.subject_id)
        a, b = to_min(s.start_time), to_min(s.end_time)
        ok = True
        if subject is None:
            bad("unknown subject"); ok = False
        if not ctx.start <= s.session_date <= ctx.end:
            bad("date outside the requested plan period"); ok = False
        elif datetime.combine(s.session_date, s.start_time) < ctx.now:
            bad("session starts in the past"); ok = False
        if b <= a:
            bad("end time must be after start time"); ok = False
        elif not MIN_SESSION <= b - a <= MAX_SESSION:
            bad(f"duration must be {MIN_SESSION}-{MAX_SESSION} minutes"); ok = False
        if a < ws or b > we:
            bad("outside the student's study hours"); ok = False
        if subject is not None and subject.exam_date and s.session_date > subject.exam_date:
            bad("scheduled after the subject's exam"); ok = False
        if ok and has_conflict(busy.get(s.session_date, []), a, b):
            bad("overlaps another session"); ok = False
        if ok:
            busy.setdefault(s.session_date, []).append((a, b))
            ai_minutes[s.session_date] += b - a
            result.append(PlannedSession(
                subject_id=s.subject_id, subject_name=subject.name, topic=s.topic, session_date=s.session_date,
                start_time=s.start_time, end_time=s.end_time, priority=s.priority, break_after_minutes=s.break_after_minutes))

    cap = ctx.hours_per_day * 60
    for day, minutes in ai_minutes.items():
        if ctx.load.get(day, 0) + minutes > cap:
            problems.append({"date": day.isoformat(), "problem": f"exceeds the {ctx.hours_per_day}-hour daily limit"})
    if problems:
        raise AIInvalidResponseError("The AI produced a timetable that breaks your study rules, so it was rejected. Please generate again.",
                                     details=problems[:10])
    return result


# ---- Weekly feedback --------------------------------------------------------------------
def build_feedback_input(a: WeeklyAnalytics, target_minutes: int) -> dict:
    return {
        "week_start": a.week_start.isoformat(),
        "week_end": a.week_end.isoformat(),
        "today": clock.today().isoformat(),
        "week_in_progress": clock.today() <= a.week_end,
        "daily_target_minutes": target_minutes,
        "total_study_minutes": a.total_study_minutes,
        "completed_tasks": a.completed_tasks,
        "pending_tasks": a.pending_tasks,
        "missed_tasks": a.missed_tasks,
        "completion_rate_percent": a.completion_rate,
        "daily": [{"day": d.day, "study_minutes": d.study_minutes, "completed_tasks": d.completed_tasks} for d in a.daily],
        "subjects": [
            {"subject_name": prompts.clean_text(s.subject_name), "completed": s.completed, "pending": s.pending,
             "missed": s.missed, "completion_rate_percent": s.completion_rate, "study_minutes": s.study_minutes}
            for s in a.subjects
        ],
    }


def request_weekly_report(provider: AIProvider, payload: dict) -> AIFeedbackReport:
    raw = provider.complete_json(prompts.WEEKLY_SYSTEM, prompts.weekly_user_prompt(payload), purpose="weekly_feedback")
    try:
        report = AIFeedbackReport.model_validate(parse_json_object(raw))
    except ValidationError as exc:
        raise _schema_error(exc, "report")
    known = {s["subject_name"].lower(): s["subject_name"] for s in payload["subjects"]}
    for item in report.subject_feedback:
        canonical = known.get(item.subject_name.strip().lower())
        if canonical is None:
            raise AIInvalidResponseError("The AI report mentioned a subject you do not have, so it was rejected. Please try again.")
        item.subject_name = canonical
    return report
