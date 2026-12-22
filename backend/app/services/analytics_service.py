"""Progress analytics and weekly productivity calculations."""
from collections import defaultdict
from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core import clock
from app.models import (
    PomodoroSession, PomodoroType, SessionStatus, StudySession, Subject, Task, TaskStatus, WeeklyProgress,
)
from app.schemas.analytics import DailyStat, SubjectProgress, WeeklyAnalytics, WeeklyFeedback
from app.services import ai_service
from app.services.session_service import refresh_overdue


def week_bounds(d: date) -> tuple[date, date]:
    monday = d - timedelta(days=d.weekday())
    return monday, monday + timedelta(days=6)


def _task_date(t: Task) -> date:
    return t.session.session_date if t.session else (t.due_date or t.created_at.date())


def weekly_analytics(db: Session, user, week_of: date | None = None) -> WeeklyAnalytics:
    refresh_overdue(db, user)
    start, end = week_bounds(week_of or clock.today())
    days = [start + timedelta(days=i) for i in range(7)]

    tasks = [
        t for t in db.scalars(select(Task).where(Task.user_id == user.id).options(joinedload(Task.session)))
        if start <= _task_date(t) <= end
    ]
    pomodoros = list(db.scalars(
        select(PomodoroSession).where(
            PomodoroSession.user_id == user.id, PomodoroSession.session_type == PomodoroType.FOCUS,
            PomodoroSession.completed.is_(True),
            PomodoroSession.completed_at >= datetime.combine(start, time.min),
            PomodoroSession.completed_at <= datetime.combine(end, time.max),
        )
    ))
    task_subject = {t.id: t.subject_id for t in db.scalars(select(Task).where(Task.user_id == user.id))}

    # Recorded study time = completed focus Pomodoros + completed sessions that have no Pomodoro record.
    minutes_by_day, minutes_by_subject = defaultdict(int), defaultdict(int)
    for p in pomodoros:
        minutes_by_day[p.completed_at.date()] += p.duration_minutes
        if p.task_id in task_subject:
            minutes_by_subject[task_subject[p.task_id]] += p.duration_minutes
    tracked_tasks = {p.task_id for p in pomodoros if p.task_id}
    completed_sessions = db.scalars(
        select(StudySession).where(
            StudySession.user_id == user.id, StudySession.status == SessionStatus.COMPLETED,
            StudySession.session_date >= start, StudySession.session_date <= end,
        ).options(joinedload(StudySession.tasks))
    ).unique()
    for s in completed_sessions:
        if not any(t.id in tracked_tasks for t in s.tasks):
            minutes_by_day[s.session_date] += s.duration_minutes
            minutes_by_subject[s.subject_id] += s.duration_minutes

    def count(status: TaskStatus, items=tasks) -> int:
        return sum(1 for t in items if t.status == status)

    completed, pending, missed = count(TaskStatus.COMPLETED), count(TaskStatus.PENDING), count(TaskStatus.MISSED)
    total = completed + pending + missed
    target = user.daily_study_hours * 60

    daily = [
        DailyStat(date=d, day=d.strftime("%a"), study_minutes=minutes_by_day[d], target_minutes=target,
                  completed_tasks=sum(1 for t in tasks if t.status == TaskStatus.COMPLETED and _task_date(t) == d))
        for d in days
    ]
    subjects = []
    for s in db.scalars(select(Subject).where(Subject.user_id == user.id).order_by(Subject.name)):
        mine = [t for t in tasks if t.subject_id == s.id]
        c, p, m = count(TaskStatus.COMPLETED, mine), count(TaskStatus.PENDING, mine), count(TaskStatus.MISSED, mine)
        if mine or minutes_by_subject[s.id]:
            subjects.append(SubjectProgress(
                subject_id=s.id, subject_name=s.name, completed=c, pending=p, missed=m, total=len(mine),
                completion_rate=round(c / len(mine) * 100, 1) if mine else 0.0, study_minutes=minutes_by_subject[s.id]))

    result = WeeklyAnalytics(
        week_start=start, week_end=end, total_study_minutes=sum(minutes_by_day[d] for d in days),
        completed_tasks=completed, pending_tasks=pending, missed_tasks=missed,
        completion_rate=round(completed / total * 100, 1) if total else 0.0, daily=daily, subjects=subjects,
    )
    _store_snapshot(db, user, result)
    return result


def _store_snapshot(db: Session, user, a: WeeklyAnalytics) -> None:
    row = db.scalar(select(WeeklyProgress).where(WeeklyProgress.user_id == user.id, WeeklyProgress.week_start == a.week_start))
    if row is None:
        row = WeeklyProgress(user_id=user.id, week_start=a.week_start)
        db.add(row)
    row.total_study_minutes, row.completed_tasks = a.total_study_minutes, a.completed_tasks
    row.pending_tasks, row.missed_tasks, row.completion_rate = a.pending_tasks, a.missed_tasks, a.completion_rate
    db.commit()


def weekly_feedback(db: Session, user, week_of: date | None = None) -> WeeklyFeedback:
    summary = weekly_analytics(db, user, week_of)
    row = db.scalar(select(WeeklyProgress).where(WeeklyProgress.user_id == user.id, WeeklyProgress.week_start == summary.week_start))
    text = row.ai_feedback if row else None
    return WeeklyFeedback(
        week_start=summary.week_start, status="available" if text else "pending_ai_integration",
        ai_available=ai_service.ai_is_available(), feedback=text, summary=summary,
    )
