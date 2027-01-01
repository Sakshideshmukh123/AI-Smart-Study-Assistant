"""Placement preparation: the student's resume and practice rounds, and the lectures watched."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core import clock
from backend.app.core.database import Base, UTCDateTime


class Resume(Base):
    """Only the text is kept, not the file."""

    __tablename__ = "resumes"

    owner_id: Mapped[UUID] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    text: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())


class PlacementRound(Base):
    __tablename__ = "placement_rounds"
    __table_args__ = (Index("ix_placement_rounds_owner_id_started_at", "owner_id", "started_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID]
    kind: Mapped[str] = mapped_column(String(20))  # aptitude, assessment, gd, project, technical, managerial, hr
    title: Mapped[str] = mapped_column(String(300))
    track: Mapped[str] = mapped_column(String(60), default="")
    role: Mapped[str] = mapped_column(String(120), default="")
    topic: Mapped[str] = mapped_column(String(300), default="")
    status: Mapped[str] = mapped_column(String(20), default="open")  # open, completed
    questions: Mapped[list] = mapped_column(JSON, default=list)  # Tests. Holds the correct answers, so it is sent only after the test.
    turns: Mapped[list] = mapped_column(JSON, default=list)  # Interviews and discussions: [{speaker, text}]
    time_limit: Mapped[int | None]  # seconds
    report: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    score: Mapped[int | None]  # 0 to 100
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class WatchedVideo(Base):
    __tablename__ = "watched_videos"

    owner_id: Mapped[UUID] = mapped_column(primary_key=True)
    video_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    watched_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())
