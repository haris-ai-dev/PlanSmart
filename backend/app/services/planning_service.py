"""Study planning: timetable generation requests and saving approved plans."""
from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.core import clock
from app.core.exceptions import BusinessRuleError, ConflictError
from app.models import SessionStatus, StudySession, Subject, Task
from app.schemas.planning import (
    PlanGenerateRequest, PlanGenerateResponse, PlanSaveRequest, PlanSaveResponse, PlannedSession,
)
from app.services import ai_service
from app.services.common import from_min, get_owned, parse_hhmm, to_min
from app.services.slots import find_free_start, has_conflict


def _load_subjects(db: Session, user, ids: list[int] | None) -> list[Subject]:
    if ids:
        return [get_owned(db, Subject, i, user, "Subject") for i in dict.fromkeys(ids)]
    stmt = select(Subject).where(Subject.user_id == user.id).options(selectinload(Subject.exams))
    return list(db.scalars(stmt))


def _busy_map(db: Session, user, start, end):
    """Existing scheduled sessions per day: (busy intervals, minutes already booked)."""
    busy, load = defaultdict(list), defaultdict(int)
    rows = db.scalars(
        select(StudySession).where(
            StudySession.user_id == user.id, StudySession.status == SessionStatus.SCHEDULED,
            StudySession.session_date >= start, StudySession.session_date <= end,
        )
    )
    for s in rows:
        busy[s.session_date].append((to_min(s.start_time), to_min(s.end_time)))
        load[s.session_date] += s.duration_minutes
    return busy, load


def _order(subjects: list[Subject], priority: str) -> list[Subject]:
    if priority == "exam":
        return sorted(subjects, key=lambda s: (s.exam_date is None, s.exam_date or clock.today(), s.name))
    if priority == "weak":
        return sorted(subjects, key=lambda s: (-len(s.topic_list), s.name))
    return sorted(subjects, key=lambda s: (-s.hours_per_week, s.name))


def generate_plan(db: Session, user, req: PlanGenerateRequest) -> PlanGenerateResponse:
    cfg = get_settings()
    subjects = _load_subjects(db, user, req.subject_ids)
    if not subjects:
        raise BusinessRuleError("Add at least one subject before generating a study plan.", code="NO_SUBJECTS")

    start = req.start_date or clock.today() + timedelta(days=1)
    if start < clock.today():
        raise BusinessRuleError("The plan cannot start in the past.", code="START_DATE_IN_PAST")
    end = start + timedelta(days=req.days - 1)
    busy, load = _busy_map(db, user, start, end)
    ordered = _order(subjects, req.priority)

    if req.use_ai:
        payload = ai_service.AITimetableInput(
            subjects=[ai_service.AISubjectInfo(subject_id=s.id, name=s.name, exam_date=s.exam_date,
                                               weak_topics=s.topic_list, hours_per_week=s.hours_per_week) for s in ordered],
            hours_per_day=req.hours_per_day, priority=req.priority, start_date=start, days=req.days,
            study_window_start=cfg.study_day_start, study_window_end=cfg.study_day_end,
            session_minutes=cfg.session_minutes,
            busy_slots=[{"date": d.isoformat(), "start": from_min(a).isoformat(), "end": from_min(b).isoformat()}
                        for d, slots in busy.items() for a, b in slots],
        )
        provider = ai_service.get_ai_provider()
        raw = ai_service.call_with_retry(lambda: provider.generate_timetable(payload))
        sessions = ai_service.validate_timetable(raw, {s.id for s in subjects}, {s.id: s.name for s in subjects})
        return PlanGenerateResponse(generator="ai", sessions=sessions, warnings=[],
                                    total_hours=round(sum(_minutes(s) for s in sessions) / 60, 1))

    ws, we, pref, dur = parse_hhmm(cfg.study_day_start), parse_hhmm(cfg.study_day_end), parse_hhmm(cfg.preferred_start), cfg.session_minutes
    now = clock.now()
    sessions: list[PlannedSession] = []
    warnings: list[str] = []
    topic_counter = defaultdict(int)
    pointer = 0

    for offset in range(req.days):
        day = start + timedelta(days=offset)
        remaining = req.hours_per_day * 60 - load[day]
        earliest = now.hour * 60 + now.minute if day == now.date() else None
        while remaining >= dur:
            active = [s for s in ordered if s.exam_date is None or day <= s.exam_date]
            if not active:
                break
            subject = active[pointer % len(active)]
            pointer += 1
            begin = find_free_start(busy[day], dur, ws, we, earliest=earliest, preferred=pref)
            if begin is None:
                warnings.append(f"No free time left on {day.strftime('%d %b')} within your study hours.")
                break
            topics = subject.topic_list
            topic = topics[topic_counter[subject.id] % len(topics)] if topics else "General revision"
            topic_counter[subject.id] += 1
            sessions.append(PlannedSession(subject_id=subject.id, subject_name=subject.name, topic=topic,
                                           session_date=day, start_time=from_min(begin), end_time=from_min(begin + dur)))
            busy[day].append((begin, begin + dur))
            remaining -= dur

    if not sessions:
        raise BusinessRuleError(
            "No study hours are available in the selected period. Free some time, add days, or increase the hours per day.",
            code="NO_AVAILABLE_STUDY_HOURS",
        )
    return PlanGenerateResponse(generator="rule_based", sessions=sessions, warnings=warnings,
                                total_hours=round(len(sessions) * dur / 60, 1))


def _minutes(s: PlannedSession) -> int:
    return to_min(s.end_time) - to_min(s.start_time)


def save_plan(db: Session, user, req: PlanSaveRequest) -> PlanSaveResponse:
    now = clock.now()
    owned = {}
    for item in req.sessions:
        if item.subject_id not in owned:
            owned[item.subject_id] = get_owned(db, Subject, item.subject_id, user, "Subject")
        if (item.session_date, item.start_time) < (now.date(), now.time()):
            raise BusinessRuleError("Study sessions cannot be scheduled in the past.", code="SESSION_IN_PAST")

    dates = [s.session_date for s in req.sessions]
    busy, _ = _busy_map(db, user, min(dates), max(dates))
    conflicts = []
    for item in sorted(req.sessions, key=lambda s: (s.session_date, s.start_time)):
        a, b = to_min(item.start_time), to_min(item.end_time)
        if has_conflict(busy[item.session_date], a, b):
            conflicts.append({"date": item.session_date.isoformat(), "start": item.start_time.isoformat(), "topic": item.topic})
        else:
            busy[item.session_date].append((a, b))
    if conflicts:
        raise ConflictError("Some sessions overlap with existing or other planned sessions.", code="SCHEDULE_CONFLICT", details=conflicts)

    created = []
    for item in req.sessions:
        session = StudySession(user_id=user.id, subject_id=item.subject_id, topic=item.topic,
                               session_date=item.session_date, start_time=item.start_time, end_time=item.end_time)
        session.tasks.append(Task(user_id=user.id, subject_id=item.subject_id, title=item.topic, due_date=item.session_date))
        db.add(session)
        created.append(session)
    db.commit()
    for s in created:
        db.refresh(s)
    return PlanSaveResponse(saved=len(created), sessions=created)
