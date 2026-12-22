"""Study sessions: queries, overdue detection and status synchronisation."""
from datetime import date

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core import clock
from app.models import SessionStatus, StudySession, Task, TaskStatus
from app.services.common import session_has_ended


def refresh_overdue(db: Session, user) -> None:
    """Mark scheduled sessions (and their pending tasks) as missed once their end time has passed."""
    now = clock.now()
    changed = False
    overdue = db.scalars(
        select(StudySession).where(
            StudySession.user_id == user.id,
            StudySession.status == SessionStatus.SCHEDULED,
            or_(
                StudySession.session_date < now.date(),
                and_(StudySession.session_date == now.date(), StudySession.end_time <= now.time()),
            ),
        )
    ).all()
    for s in overdue:
        s.status = SessionStatus.MISSED
        for t in s.tasks:
            if t.status == TaskStatus.PENDING:
                t.status = TaskStatus.MISSED
        changed = True
    stale = db.scalars(
        select(Task).where(
            Task.user_id == user.id, Task.session_id.is_(None), Task.status == TaskStatus.PENDING,
            Task.due_date.is_not(None), Task.due_date < now.date(),
        )
    ).all()
    for t in stale:
        t.status = TaskStatus.MISSED
        changed = True
    if changed:
        db.commit()


def sync_session_status(session: StudySession) -> None:
    """Keep a session's status consistent with its tasks."""
    tasks = session.tasks
    if tasks and all(t.status == TaskStatus.COMPLETED for t in tasks):
        session.status = SessionStatus.COMPLETED
    elif session_has_ended(session):
        session.status = SessionStatus.MISSED
        for t in tasks:
            if t.status != TaskStatus.COMPLETED:
                t.status = TaskStatus.MISSED
    else:
        session.status = SessionStatus.SCHEDULED
        for t in tasks:
            if t.status != TaskStatus.COMPLETED:
                t.status = TaskStatus.PENDING


def list_sessions(
    db: Session, user, date_from: date | None = None, date_to: date | None = None,
    status: SessionStatus | None = None, subject_id: int | None = None,
) -> list[StudySession]:
    refresh_overdue(db, user)
    stmt = (
        select(StudySession)
        .where(StudySession.user_id == user.id)
        .options(joinedload(StudySession.subject), selectinload(StudySession.tasks))
        .order_by(StudySession.session_date, StudySession.start_time)
    )
    if date_from:
        stmt = stmt.where(StudySession.session_date >= date_from)
    if date_to:
        stmt = stmt.where(StudySession.session_date <= date_to)
    if status:
        stmt = stmt.where(StudySession.status == status)
    if subject_id:
        stmt = stmt.where(StudySession.subject_id == subject_id)
    return list(db.scalars(stmt))
