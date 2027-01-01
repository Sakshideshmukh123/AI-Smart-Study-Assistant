"""Assessments, attempts and marked answers.

A quiz is the assessment. Its questions stay together in one column because they are
written once, are never edited, and are always read as a set. A question is identified
by its quiz and its position.
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.core import clock
from backend.app.core.database import Base, UTCDateTime


class Quiz(Base):
    __tablename__ = "quizzes"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(index=True)
    subject_id: Mapped[UUID | None] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), index=True)
    title: Mapped[str] = mapped_column(String(200), default="Practice quiz")
    mode: Mapped[str] = mapped_column(String(20))
    # Questions with their correct answers. Never send this column to the browser before the quiz is submitted.
    questions: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())


class Attempt(Base):
    __tablename__ = "assessment_attempts"
    __table_args__ = (
        # At most one open attempt for each quiz, even when two requests arrive together.
        Index("uq_assessment_attempts_open", "quiz_id", unique=True,
              sqlite_where=text("status = 'in_progress'"), postgresql_where=text("status = 'in_progress'")),
        Index("ix_assessment_attempts_owner_id_submitted_at", "owner_id", "submitted_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID]
    quiz_id: Mapped[UUID] = mapped_column(ForeignKey("quizzes.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="in_progress")  # in_progress, submitted
    # After the first attempt the student has seen the answers, so a retry says little about what they know.
    is_retry: Mapped[bool] = mapped_column(default=False)
    score: Mapped[int | None]
    total_marks: Mapped[int]
    duration_seconds: Mapped[int | None]
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())
    submitted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    quiz: Mapped[Quiz] = relationship()
    responses: Mapped[list["Response"]] = relationship(order_by="Response.position")


class Response(Base):
    __tablename__ = "question_responses"
    __table_args__ = (UniqueConstraint("attempt_id", "position", name="uq_question_responses_attempt_id_position"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    attempt_id: Mapped[UUID] = mapped_column(ForeignKey("assessment_attempts.id", ondelete="CASCADE"))
    position: Mapped[int]
    topic: Mapped[str] = mapped_column(String(200))
    topic_title: Mapped[str] = mapped_column(String(300))
    submitted_answer: Mapped[int | None]
    is_correct: Mapped[bool]
    awarded_marks: Mapped[int]
