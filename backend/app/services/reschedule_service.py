"""Automatic rescheduling engine for missed study sessions."""
from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.config import get_settings
from app.core import clock
from app.models import SessionStatus, StudySession, TaskStatus
from app.schemas.reschedule import RescheduleItem, RescheduleRequest, RescheduleResponse, UnscheduledItem
from app.services.common import from_min, parse_hhmm, to_min
from app.services.session_service import list_sessions, refresh_overdue
from app.services.slots import find_free_start


def reschedule_missed(db: Session, user, req: RescheduleRequest) -> RescheduleResponse:
    cfg = get_settings()
    ws, we = parse_hhmm(cfg.study_day_start), parse_hhmm(cfg.study_day_end)
    refresh_overdue(db, user)
    now = clock.now()
    today = now.date()
    horizon = today + timedelta(days=req.days_ahead)

    # 1-2. Missed sessions that still have incomplete work. Completed work is never moved.
    missed = [
        s for s in db.scalars(
            select(StudySession)
            .where(StudySession.user_id == user.id, StudySession.status == SessionStatus.MISSED)
            .options(joinedload(StudySession.subject), selectinload(StudySession.tasks))
            .order_by(StudySession.session_date, StudySession.start_time)
        )
        if not s.tasks or any(t.status != TaskStatus.COMPLETED for t in s.tasks)
    ]

    # 3. Existing future sessions are treated as busy time; the daily cap is the student's study-hour limit.
    busy, load = defaultdict(list), defaultdict(int)
    for s in db.scalars(
        select(StudySession).where(
            StudySession.user_id == user.id, StudySession.status == SessionStatus.SCHEDULED,
            StudySession.session_date >= today, StudySession.session_date <= horizon,
        )
    ):
        busy[s.session_date].append((to_min(s.start_time), to_min(s.end_time)))
        load[s.session_date] += s.duration_minutes
    cap = user.daily_study_hours * 60

    moves, unscheduled = [], []
    # 4-6. Find a conflict-free slot for each missed session, earliest day first.
    for s in missed:
        dur = s.duration_minutes
        placed = False
        deadline = s.subject.exam_date  # nearest upcoming exam: sessions must not be placed after it
        if s.subject.exams_over:
            unscheduled.append(UnscheduledItem(
                session_id=s.id, topic=s.topic,
                reason=f"The exam for {s.subject.name} has already taken place, so this session was not rescheduled."))
            continue
        for offset in range(req.days_ahead + 1):
            day = today + timedelta(days=offset)
            if deadline and day > deadline:
                break
            if load[day] + dur > cap:
                continue
            earliest = now.hour * 60 + now.minute if day == today else None
            begin = find_free_start(busy[day], dur, ws, we, earliest=earliest)
            if begin is None:
                continue
            busy[day].append((begin, begin + dur))
            load[day] += dur
            moves.append((s, day, begin, begin + dur))
            placed = True
            break
        if not placed:
            where = (f"before your {s.subject.name} exam on {deadline.strftime('%d %b')}" if deadline
                     else f"in the next {req.days_ahead} days")
            unscheduled.append(UnscheduledItem(
                session_id=s.id, topic=s.topic,
                reason=(f"No free {dur}-minute slot within your {user.daily_study_hours}-hour daily study limit "
                        f"{where}. Increase your daily study hours or free some time."),
            ))

    items = [
        RescheduleItem(session_id=s.id, topic=s.topic, subject_name=s.subject.name, from_date=s.session_date,
                       from_start=s.start_time, to_date=day, to_start=from_min(a), to_end=from_min(b))
        for s, day, a, b in moves
    ]

    # 7. Update study-session records.
    applied = bool(moves) and not req.dry_run
    if applied:
        for s, day, a, b in moves:
            s.session_date, s.start_time, s.end_time = day, from_min(a), from_min(b)
            s.status = SessionStatus.SCHEDULED
            for t in s.tasks:
                if t.status != TaskStatus.COMPLETED:
                    t.status = TaskStatus.PENDING
        db.commit()

    # 8. Return the revised timetable.
    timetable = list_sessions(db, user, date_from=today, date_to=horizon, status=SessionStatus.SCHEDULED)

    if not missed:
        message = "You have no missed sessions to reschedule."
    else:
        verb = "were moved" if applied else "can be moved"
        message = f"{len(items)} of {len(missed)} missed sessions {verb} to new slots."
        if unscheduled:
            message += f" {len(unscheduled)} could not be placed."
    return RescheduleResponse(applied=applied, message=message, rescheduled=items, unscheduled=unscheduled, timetable=timetable)
