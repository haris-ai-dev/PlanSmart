from datetime import date, time

from pydantic import BaseModel, Field

from app.schemas.task import SessionOut


class RescheduleRequest(BaseModel):
    days_ahead: int = Field(default=7, ge=1, le=30)
    dry_run: bool = False


class RescheduleItem(BaseModel):
    session_id: int
    topic: str
    subject_name: str
    from_date: date
    from_start: time
    to_date: date
    to_start: time
    to_end: time


class UnscheduledItem(BaseModel):
    session_id: int
    topic: str
    reason: str


class RescheduleResponse(BaseModel):
    applied: bool
    message: str
    rescheduled: list[RescheduleItem]
    unscheduled: list[UnscheduledItem]
    timetable: list[SessionOut]
