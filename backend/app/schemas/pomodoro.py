from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import PomodoroType


class PomodoroCreate(BaseModel):
    session_type: PomodoroType = PomodoroType.FOCUS
    duration_minutes: int = Field(ge=1, le=180)
    completed: bool = True
    task_id: int | None = None
    completed_at: datetime | None = None


class PomodoroOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    task_id: int | None
    session_type: PomodoroType
    duration_minutes: int
    completed: bool
    completed_at: datetime


class PomodoroHistory(BaseModel):
    records: list[PomodoroOut]
    total_focus_minutes: int
    completed_focus_sessions: int
