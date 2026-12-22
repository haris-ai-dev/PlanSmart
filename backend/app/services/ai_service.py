"""AI integration layer (prepared in Phase 6, implemented in Phase 7).

Defines the provider interface, the structured input sent to an AI model, the response
schemas the backend will accept, validation of AI output, and retry handling.
No API key is read from source code; keys come only from environment settings.
"""
import time as _time
from abc import ABC, abstractmethod
from datetime import date, time

from pydantic import BaseModel, Field, ValidationError

from app.config import get_settings
from app.core.exceptions import AIServiceUnavailableError, BusinessRuleError
from app.schemas.analytics import WeeklyAnalytics
from app.schemas.planning import PlannedSession


# ---- Structured input -------------------------------------------------------
class AISubjectInfo(BaseModel):
    subject_id: int
    name: str
    exam_date: date | None
    weak_topics: list[str]
    hours_per_week: int


class AITimetableInput(BaseModel):
    subjects: list[AISubjectInfo]
    hours_per_day: int
    priority: str
    start_date: date
    days: int
    study_window_start: str
    study_window_end: str
    session_minutes: int
    busy_slots: list[dict]


class AIWeeklySummary(BaseModel):
    week_start: date
    total_study_minutes: int
    completed_tasks: int
    pending_tasks: int
    missed_tasks: int
    completion_rate: float
    daily_study_minutes: dict[str, int]
    subject_completion: dict[str, float]


# ---- Expected AI response schemas -------------------------------------------
class AIPlannedSession(BaseModel):
    subject_id: int
    topic: str = Field(min_length=1, max_length=150)
    session_date: date
    start_time: time
    end_time: time


class AITimetableResponse(BaseModel):
    sessions: list[AIPlannedSession] = Field(min_length=1)


class AIFeedbackResponse(BaseModel):
    feedback: str = Field(min_length=20, max_length=2000)


# ---- Provider interface -----------------------------------------------------
class AITransientError(Exception):
    """Raised by providers for temporary failures (timeouts, rate limits). Retried automatically."""


class AIProvider(ABC):
    name = "base"

    @abstractmethod
    def generate_timetable(self, data: AITimetableInput) -> dict: ...

    @abstractmethod
    def generate_weekly_feedback(self, summary: AIWeeklySummary) -> dict: ...


class NullAIProvider(AIProvider):
    """Used until Phase 7 connects Groq / Gemini."""

    name = "none"
    _msg = "The AI service is not available yet. Use the standard planner, or try again later."

    def generate_timetable(self, data):
        raise AIServiceUnavailableError(self._msg)

    def generate_weekly_feedback(self, summary):
        raise AIServiceUnavailableError(self._msg)


def get_ai_provider() -> AIProvider:
    # Phase 7: return GroqProvider / GeminiProvider based on settings.ai_provider.
    get_settings()
    return NullAIProvider()


def ai_is_available() -> bool:
    return get_ai_provider().name != "none"


def call_with_retry(fn, attempts: int = 3, delay: float = 0.5):
    """Call a provider function, retrying temporary failures with a short back-off."""
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except AITransientError:
            if attempt == attempts:
                raise AIServiceUnavailableError("The AI service is busy. Please try again in a moment.", retry_after=30)
            _time.sleep(delay * attempt)


# ---- Builders and validators -------------------------------------------------
def build_weekly_summary(a: WeeklyAnalytics) -> AIWeeklySummary:
    return AIWeeklySummary(
        week_start=a.week_start,
        total_study_minutes=a.total_study_minutes,
        completed_tasks=a.completed_tasks,
        pending_tasks=a.pending_tasks,
        missed_tasks=a.missed_tasks,
        completion_rate=a.completion_rate,
        daily_study_minutes={d.day: d.study_minutes for d in a.daily},
        subject_completion={s.subject_name: s.completion_rate for s in a.subjects},
    )


def validate_timetable(raw: dict, allowed_subject_ids: set[int], names: dict[int, str]) -> list[PlannedSession]:
    """Validate untrusted AI output before it can reach the student or the database."""
    try:
        parsed = AITimetableResponse.model_validate(raw)
    except ValidationError:
        raise AIServiceUnavailableError("The AI service returned an unusable timetable. Please try again.")
    sessions = []
    for s in parsed.sessions:
        if s.subject_id not in allowed_subject_ids or s.end_time <= s.start_time:
            raise AIServiceUnavailableError("The AI service returned an invalid timetable. Please try again.")
        sessions.append(PlannedSession(**s.model_dump(), subject_name=names[s.subject_id]))
    if not sessions:
        raise BusinessRuleError("The AI service did not return any study sessions.", code="EMPTY_AI_TIMETABLE")
    return sessions
