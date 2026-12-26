from datetime import date

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core import clock
from app.database import Base


class Subject(Base):
    __tablename__ = "subjects"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_subject_user_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    weak_topics: Mapped[str] = mapped_column(Text, default="")
    hours_per_week: Mapped[int] = mapped_column(Integer, default=5)

    user: Mapped["User"] = relationship(back_populates="subjects")  # noqa: F821
    exams: Mapped[list["Exam"]] = relationship(back_populates="subject", cascade="all, delete-orphan", passive_deletes=True, order_by="Exam.exam_date")  # noqa: F821
    sessions: Mapped[list["StudySession"]] = relationship(back_populates="subject", cascade="all, delete-orphan", passive_deletes=True)  # noqa: F821
    tasks: Mapped[list["Task"]] = relationship(back_populates="subject", cascade="all, delete-orphan", passive_deletes=True)  # noqa: F821

    @property
    def exam_date(self) -> date | None:
        """Nearest upcoming exam date, used by the subject form in the UI."""
        upcoming = [e.exam_date for e in self.exams if e.exam_date >= clock.today()]
        return min(upcoming) if upcoming else None

    @property
    def exams_over(self) -> bool:
        """True when the subject has exams but none of them is still to come."""
        return bool(self.exams) and self.exam_date is None

    @property
    def topic_list(self) -> list[str]:
        return [t.strip() for t in self.weak_topics.split(",") if t.strip()]
