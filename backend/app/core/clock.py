"""Single source of 'now' so business rules are testable."""
from datetime import date, datetime, timezone


def now() -> datetime:
    return datetime.now()


def today() -> date:
    return now().date()


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)
