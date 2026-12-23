from datetime import date, time
from typing import Literal

from pydantic import BaseModel, Field, computed_field, model_validator

from app.schemas.task import SessionOut


class PlanGenerateRequest(BaseModel):
    subject_ids: list[int] | None = None
    hours_per_day: int = Field(default=3, ge=1, le=12)
    priority: Literal["exam", "weak", "balanced"] = "exam"
    days: int = Field(default=7, ge=1, le=30)
    start_date: date | None = None
    session_minutes: int | None = Field(default=None, ge=25, le=120)
    break_minutes: int = Field(default=10, ge=0, le=30)
    use_ai: bool = True  # false returns the built-in rule-based timetable instead of an AI one


class PlannedSession(BaseModel):
    subject_id: int
    subject_name: str | None = None
    topic: str = Field(min_length=1, max_length=150)
    session_date: date
    start_time: time
    end_time: time
    priority: Literal["high", "medium", "low"] | None = None
    break_after_minutes: int | None = Field(default=None, ge=0, le=60)

    @computed_field
    @property
    def duration_minutes(self) -> int:
        return (self.end_time.hour * 60 + self.end_time.minute) - (self.start_time.hour * 60 + self.start_time.minute)

    @model_validator(mode="after")
    def _order(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time.")
        return self


class PlanGenerateResponse(BaseModel):
    generator: Literal["rule_based", "ai"]
    provider: str | None = None
    model: str | None = None
    notes: str | None = None
    sessions: list[PlannedSession]
    total_hours: float
    warnings: list[str]


class PlanSaveRequest(BaseModel):
    sessions: list[PlannedSession] = Field(min_length=1, max_length=300)


class PlanSaveResponse(BaseModel):
    saved: int
    sessions: list[SessionOut]
