from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import SessionStatus, TaskStatus


class TaskCreate(BaseModel):
    subject_id: int
    title: str = Field(min_length=1, max_length=150)
    session_id: int | None = None
    due_date: date | None = None


class TaskStatusUpdate(BaseModel):
    status: Literal["pending", "completed"]


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    subject_id: int
    subject_name: str
    session_id: int | None
    title: str
    due_date: date | None
    status: TaskStatus
    completed_at: datetime | None


class TaskBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    status: TaskStatus


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    subject_id: int
    subject_name: str
    topic: str
    session_date: date
    start_time: time
    end_time: time
    status: SessionStatus
    tasks: list[TaskBrief]
