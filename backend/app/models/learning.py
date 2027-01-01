"""What a student plans and does: subjects, topics, goals, tasks, study sessions and preferences."""

from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core import clock
from backend.app.core.database import Base, UTCDateTime


class Preferences(Base):
    __tablename__ = "student_preferences"

    owner_id: Mapped[UUID] = mapped_column(primary_key=True)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    target_date: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(10), default="active")  # active, archived
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())


class Topic(Base):
    __tablename__ = "topics"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(index=True)
    subject_id: Mapped[UUID] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    description: Mapped[str] = mapped_column(Text, default="")
    position: Mapped[int] = mapped_column(default=0)
    # The same key as the evidence map and quiz answers. Empty only for topics typed by hand in older versions.
    evidence_key: Mapped[str | None] = mapped_column(String(200))
    # Set by the student. It means "I studied this", not "I have shown that I know this".
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())


class Goal(Base):
    __tablename__ = "learning_goals"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(index=True)
    subject_id: Mapped[UUID | None] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    goal_type: Mapped[str] = mapped_column(String(30))
    metric: Mapped[str] = mapped_column(String(30), default="manual")
    target_value: Mapped[int]
    current_value: Mapped[int] = mapped_column(default=0)
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    start_date: Mapped[date]
    deadline: Mapped[date | None]
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())


class StudyTask(Base):
    __tablename__ = "study_tasks"
    __table_args__ = (Index("ix_study_tasks_owner_id_scheduled_at", "owner_id", "scheduled_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID]
    subject_id: Mapped[UUID | None] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    scheduled_at: Mapped[datetime] = mapped_column(UTCDateTime)
    deadline: Mapped[datetime | None] = mapped_column(UTCDateTime)
    estimated_minutes: Mapped[int] = mapped_column(default=30)
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    # Who made the task. Only "student" today. A planning agent must use its own value.
    source: Mapped[str] = mapped_column(String(20), default="student")
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())


class StudySession(Base):
    __tablename__ = "study_sessions"
    __table_args__ = (
        Index("uq_study_sessions_open", "owner_id", unique=True,
              sqlite_where=text("status in ('running', 'paused')"), postgresql_where=text("status in ('running', 'paused')")),
        Index("ix_study_sessions_owner_id_started_at", "owner_id", "started_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID]
    subject_id: Mapped[UUID | None] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), index=True)
    planned_minutes: Mapped[int]
    status: Mapped[str] = mapped_column(String(20), default="running")  # running, paused, completed
    active_seconds: Mapped[int] = mapped_column(default=0)  # Time before the last pause
    resumed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)  # Set only while running
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
