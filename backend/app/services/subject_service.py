from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.core.exceptions import ConflictError, NotFoundError, BusinessRuleError
from app.models import Exam, Subject
from app.schemas.exam import ExamCreate, ExamUpdate
from app.schemas.subject import SubjectCreate, SubjectUpdate
from app.services.common import get_owned


def _ensure_future(d):
    if d < clock.today():
        raise BusinessRuleError("The exam date cannot be in the past.", code="EXAM_DATE_IN_PAST")


def _assert_unique_name(db: Session, user, name: str, exclude_id: int | None = None):
    stmt = select(Subject.id).where(Subject.user_id == user.id, func.lower(Subject.name) == name.lower())
    found = db.scalar(stmt)
    if found is not None and found != exclude_id:
        raise ConflictError(f"You already have a subject named '{name}'.", code="SUBJECT_EXISTS")


def list_subjects(db: Session, user) -> list[Subject]:
    stmt = select(Subject).where(Subject.user_id == user.id).options(selectinload(Subject.exams)).order_by(Subject.name)
    return list(db.scalars(stmt))


def get_subject(db: Session, user, subject_id: int) -> Subject:
    return get_owned(db, Subject, subject_id, user, "Subject")


def create_subject(db: Session, user, data: SubjectCreate) -> Subject:
    _assert_unique_name(db, user, data.name)
    if data.exam_date:
        _ensure_future(data.exam_date)
    subject = Subject(user_id=user.id, name=data.name, weak_topics=data.weak_topics, hours_per_week=data.hours_per_week)
    if data.exam_date:
        subject.exams.append(Exam(user_id=user.id, title="Final exam", exam_date=data.exam_date))
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject


def update_subject(db: Session, user, subject_id: int, data: SubjectUpdate) -> Subject:
    subject = get_subject(db, user, subject_id)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("name"):
        _assert_unique_name(db, user, changes["name"], exclude_id=subject.id)
    exam_date = changes.pop("exam_date", None)
    for field, value in changes.items():
        if value is not None:
            setattr(subject, field, value)
    if exam_date:
        _ensure_future(exam_date)
        upcoming = [e for e in subject.exams if e.exam_date >= clock.today()]
        target = upcoming[0] if upcoming else None
        if target:
            target.exam_date = exam_date
        else:
            subject.exams.append(Exam(user_id=user.id, title="Final exam", exam_date=exam_date))
    db.commit()
    db.refresh(subject)
    return subject


def delete_subject(db: Session, user, subject_id: int) -> None:
    subject = get_subject(db, user, subject_id)
    db.delete(subject)
    db.commit()


# ---- Exams -----------------------------------------------------------------
def list_exams(db: Session, user, subject_id: int | None = None) -> list[Exam]:
    stmt = select(Exam).where(Exam.user_id == user.id).order_by(Exam.exam_date)
    if subject_id is not None:
        stmt = stmt.where(Exam.subject_id == subject_id)
    return list(db.scalars(stmt))


def create_exam(db: Session, user, data: ExamCreate) -> Exam:
    get_subject(db, user, data.subject_id)
    _ensure_future(data.exam_date)
    exam = Exam(user_id=user.id, **data.model_dump())
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return exam


def update_exam(db: Session, user, exam_id: int, data: ExamUpdate) -> Exam:
    exam = get_owned(db, Exam, exam_id, user, "Exam")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("exam_date"):
        _ensure_future(changes["exam_date"])
    for field, value in changes.items():
        if value is not None or field == "notes":
            setattr(exam, field, value)
    db.commit()
    db.refresh(exam)
    return exam


def delete_exam(db: Session, user, exam_id: int) -> None:
    exam = get_owned(db, Exam, exam_id, user, "Exam")
    db.delete(exam)
    db.commit()
