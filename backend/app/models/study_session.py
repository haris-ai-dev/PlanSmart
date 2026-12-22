from datetime import date, time

from sqlalchemy import CheckConstraint, Date, Enum, ForeignKey, Index, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import SessionStatus


class StudySession(Base):
    __tablename__ = "study_sessions"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="ck_session_time_order"),
        Index("ix_session_user_date", "user_id", "session_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), index=True)
    topic: Mapped[str] = mapped_column(String(150))
    session_date: Mapped[date] = mapped_column(Date)
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    status: Mapped[SessionStatus] = mapped_column(
        Enum(SessionStatus, native_enum=False, validate_strings=True, length=20), default=SessionStatus.SCHEDULED
    )

    subject: Mapped["Subject"] = relationship(back_populates="sessions")  # noqa: F821
    tasks: Mapped[list["Task"]] = relationship(back_populates="session", passive_deletes=True)  # noqa: F821

    @property
    def subject_name(self) -> str:
        return self.subject.name

    @property
    def duration_minutes(self) -> int:
        return (self.end_time.hour * 60 + self.end_time.minute) - (self.start_time.hour * 60 + self.start_time.minute)
