"""Schemas for data sent to, and accepted from, the AI provider."""
from datetime import date, time
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

Line = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]


# ---- Timetable: what the AI must return ---------------------------------------
class AITimetableSession(BaseModel):
    subject_id: int
    topic: str = Field(min_length=1, max_length=150)
    session_date: date
    start_time: time
    end_time: time
    priority: Literal["high", "medium", "low"] = "medium"
    break_after_minutes: int = Field(default=0, ge=0, le=60)

    @field_validator("topic")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("topic must not be empty")
        return v


class AITimetableOutput(BaseModel):
    sessions: list[AITimetableSession] = Field(min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=500)


# ---- Weekly feedback: what the AI must return ---------------------------------
class SubjectFeedback(BaseModel):
    subject_name: str = Field(min_length=1, max_length=100)
    feedback: str = Field(min_length=10, max_length=500)


class AIFeedbackReport(BaseModel):
    weekly_summary: str = Field(min_length=20, max_length=800)
    productivity_analysis: str = Field(min_length=20, max_length=1200)
    strengths: list[Line] = Field(min_length=1, max_length=5)
    improvement_areas: list[Line] = Field(min_length=1, max_length=5)
    subject_feedback: list[SubjectFeedback] = Field(default_factory=list, max_length=20)
    recommendations: list[Line] = Field(min_length=2, max_length=6)
