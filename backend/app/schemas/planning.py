from datetime import date, time
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.task import SessionOut


class PlanGenerateRequest(BaseModel):
    subject_ids: list[int] | None = None
    hours_per_day: int = Field(default=3, ge=1, le=12)
    priority: Literal["exam", "weak", "balanced"] = "exam"
    days: int = Field(default=7, ge=1, le=30)
    start_date: date | None = None
    use_ai: bool = False


class PlannedSession(BaseModel):
    subject_id: int
    subject_name: str | None = None
    topic: str = Field(min_length=1, max_length=150)
    session_date: date
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def _order(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time.")
        return self


class PlanGenerateResponse(BaseModel):
    generator: Literal["rule_based", "ai"]
    sessions: list[PlannedSession]
    total_hours: float
    warnings: list[str]


class PlanSaveRequest(BaseModel):
    sessions: list[PlannedSession] = Field(min_length=1, max_length=300)


class PlanSaveResponse(BaseModel):
    saved: int
    sessions: list[SessionOut]
