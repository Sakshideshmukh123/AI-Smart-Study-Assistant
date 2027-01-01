"""Recommendations, bookmarks and the activity timeline."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core import clock
from backend.app.core.database import Base, UTCDateTime


class Recommendation(Base):
    __tablename__ = "recommendations"
    __table_args__ = (
        Index("uq_recommendations_open", "owner_id", "rule_key", unique=True,
              sqlite_where=text("status in ('active', 'accepted')"), postgresql_where=text("status in ('active', 'accepted')")),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(index=True)
    subject_id: Mapped[UUID | None] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), index=True)
    source: Mapped[str] = mapped_column(String(20), default="rules")
    recommendation_type: Mapped[str] = mapped_column(String(30))
    rule_key: Mapped[str] = mapped_column(String(260))  # The rule and what it is about, so it is not repeated
    title: Mapped[str] = mapped_column(String(300))
    reason: Mapped[str] = mapped_column(Text)
    evidence: Mapped[str] = mapped_column(Text)
    action_label: Mapped[str] = mapped_column(String(80))
    action_url: Mapped[str] = mapped_column(String(400))
    priority: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(20), default="active")  # active, accepted, dismissed, completed, expired
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now(), onupdate=lambda: clock.now())


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (Index("ix_bookmarks_resource_id", "resource_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(index=True)
    subject_id: Mapped[UUID | None] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), index=True)
    resource_type: Mapped[str] = mapped_column(String(20))
    resource_id: Mapped[UUID | None]  # Empty when the saved text has no other home, such as a generated question
    position: Mapped[int | None]  # The question's place in its quiz
    title: Mapped[str] = mapped_column(String(300))
    content: Mapped[str] = mapped_column(Text, default="")
    annotation: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())


class Activity(Base):
    """What happened and to which item. It holds no titles or text, so deleting an item removes its content everywhere."""

    __tablename__ = "activity_logs"
    __table_args__ = (Index("ix_activity_logs_owner_id_created_at", "owner_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID]
    activity_type: Mapped[str] = mapped_column(String(40))
    resource_type: Mapped[str] = mapped_column(String(20))
    resource_id: Mapped[UUID]
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())
