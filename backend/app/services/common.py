"""Shared helpers: ownership checks and clock-based time rules."""
from datetime import datetime, time

from sqlalchemy.orm import Session

from app.core import clock
from app.core.exceptions import ForbiddenError, NotFoundError


def get_owned(db: Session, model, obj_id: int, user, label: str):
    """Load a record and enforce that it belongs to the signed-in student."""
    obj = db.get(model, obj_id)
    if obj is None:
        raise NotFoundError(f"{label} not found.")
    if obj.user_id != user.id:
        raise ForbiddenError(f"You do not have access to this {label.lower()}.")
    return obj


def to_min(t: time) -> int:
    return t.hour * 60 + t.minute


def from_min(m: int) -> time:
    return time(m // 60, m % 60)


def parse_hhmm(value: str) -> int:
    h, m = value.split(":")
    return int(h) * 60 + int(m)


def session_has_ended(session) -> bool:
    return datetime.combine(session.session_date, session.end_time) <= clock.now()
