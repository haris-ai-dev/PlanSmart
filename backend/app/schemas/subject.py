from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.exam import ExamOut


def _clean(v: str | None) -> str | None:
    return " ".join(v.split()) if isinstance(v, str) else v


class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    weak_topics: str = Field(default="", max_length=1000)
    hours_per_week: int = Field(ge=1, le=60)
    exam_date: date | None = None

    _strip = field_validator("name", mode="before")(_clean)


class SubjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    weak_topics: str | None = Field(default=None, max_length=1000)
    hours_per_week: int | None = Field(default=None, ge=1, le=60)
    exam_date: date | None = None

    _strip = field_validator("name", mode="before")(_clean)


class SubjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    weak_topics: str
    hours_per_week: int
    exam_date: date | None
    exams: list[ExamOut]
