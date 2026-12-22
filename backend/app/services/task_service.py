from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core import clock
from app.core.exceptions import BusinessRuleError
from app.models import StudySession, Task, TaskStatus
from app.schemas.task import TaskCreate
from app.services.common import get_owned
from app.services.session_service import refresh_overdue, sync_session_status
from app.services.subject_service import get_subject


def list_tasks(db: Session, user, status: TaskStatus | None = None, subject_id: int | None = None) -> list[Task]:
    refresh_overdue(db, user)
    stmt = select(Task).where(Task.user_id == user.id).options(joinedload(Task.subject)).order_by(Task.id)
    if status:
        stmt = stmt.where(Task.status == status)
    if subject_id:
        stmt = stmt.where(Task.subject_id == subject_id)
    return list(db.scalars(stmt))


def create_task(db: Session, user, data: TaskCreate) -> Task:
    get_subject(db, user, data.subject_id)
    if data.session_id is not None:
        session = get_owned(db, StudySession, data.session_id, user, "Study session")
        if session.subject_id != data.subject_id:
            raise BusinessRuleError("The task's subject must match the study session's subject.", code="SUBJECT_MISMATCH")
    task = Task(user_id=user.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_task_status(db: Session, user, task_id: int, status: str) -> Task:
    task = get_owned(db, Task, task_id, user, "Task")
    task.status = TaskStatus(status)
    task.completed_at = clock.utcnow() if task.status == TaskStatus.COMPLETED else None
    if task.session is not None:
        sync_session_status(task.session)
    db.commit()
    db.refresh(task)
    return task
