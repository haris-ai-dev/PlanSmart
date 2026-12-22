from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Enum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core import clock
from app.database import Base
from app.models.enums import PomodoroType


class PomodoroSession(Base):
    __tablename__ = "pomodoro_sessions"
    __table_args__ = (CheckConstraint("duration_minutes > 0", name="ck_pomodoro_duration"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True)
    session_type: Mapped[PomodoroType] = mapped_column(
        Enum(PomodoroType, native_enum=False, validate_strings=True, length=20), default=PomodoroType.FOCUS
    )
    duration_minutes: Mapped[int] = mapped_column(Integer)
    completed: Mapped[bool] = mapped_column(Boolean, default=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, default=clock.now)
