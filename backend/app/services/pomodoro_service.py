from datetime import date, datetime, time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.exceptions import BusinessRuleError
from app.models import PomodoroSession, PomodoroType, Task
from app.schemas.pomodoro import PomodoroCreate, PomodoroHistory
from app.services.common import get_owned


def record(db: Session, user, data: PomodoroCreate) -> PomodoroSession:
    if data.task_id is not None:
        get_owned(db, Task, data.task_id, user, "Task")
    completed_at = data.completed_at or clock.now()
    if (completed_at - clock.now()).total_seconds() > 60:
        raise BusinessRuleError("A Pomodoro session cannot be completed in the future.", code="FUTURE_SESSION")
    rec = PomodoroSession(
        user_id=user.id, task_id=data.task_id, session_type=data.session_type,
        duration_minutes=data.duration_minutes, completed=data.completed, completed_at=completed_at,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def history(db: Session, user, date_from: date | None = None, date_to: date | None = None) -> PomodoroHistory:
    stmt = select(PomodoroSession).where(PomodoroSession.user_id == user.id).order_by(PomodoroSession.completed_at.desc())
    if date_from:
        stmt = stmt.where(PomodoroSession.completed_at >= datetime.combine(date_from, time.min))
    if date_to:
        stmt = stmt.where(PomodoroSession.completed_at <= datetime.combine(date_to, time.max))
    records = list(db.scalars(stmt))
    focus = [r for r in records if r.session_type == PomodoroType.FOCUS and r.completed]
    return PomodoroHistory(
        records=records,
        total_focus_minutes=sum(r.duration_minutes for r in focus),
        completed_focus_sessions=len(focus),
    )
