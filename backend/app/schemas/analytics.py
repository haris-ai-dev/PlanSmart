from datetime import date, datetime

from pydantic import BaseModel

from app.schemas.ai import AIFeedbackReport


class DailyStat(BaseModel):
    date: date
    day: str
    study_minutes: int
    target_minutes: int
    completed_tasks: int


class SubjectProgress(BaseModel):
    subject_id: int
    subject_name: str
    completed: int
    pending: int
    missed: int
    total: int
    completion_rate: float
    study_minutes: int


class WeeklyAnalytics(BaseModel):
    week_start: date
    week_end: date
    total_study_minutes: int
    completed_tasks: int
    pending_tasks: int
    missed_tasks: int
    completion_rate: float
    daily: list[DailyStat]
    subjects: list[SubjectProgress]


class WeeklyFeedback(BaseModel):
    week_start: date
    status: str  # "available"
    ai_available: bool
    stale: bool  # True when study data changed after the report was generated
    generated_at: datetime | None
    provider: str | None
    model: str | None
    report: AIFeedbackReport
    summary: WeeklyAnalytics
