from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class ExamCreate(BaseModel):
    subject_id: int
    title: str = Field(default="Final exam", min_length=1, max_length=100)
    exam_date: date
    notes: str | None = Field(default=None, max_length=500)


class ExamUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    exam_date: date | None = None
    notes: str | None = Field(default=None, max_length=500)


class ExamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    subject_id: int
    title: str
    exam_date: date
    notes: str | None
