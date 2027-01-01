"""Uploaded documents and their extracted text."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core import clock
from backend.app.core.database import Base, UTCDateTime


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(index=True)
    subject_id: Mapped[UUID | None] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"), index=True)
    category: Mapped[str] = mapped_column(String(20))
    filename: Mapped[str] = mapped_column(String(255))  # Shown to the user. Never used as a path.
    storage_key: Mapped[str | None] = mapped_column(String(120))  # Empty for files saved before originals were kept.
    file_type: Mapped[str] = mapped_column(String(10), default="pdf")
    file_size: Mapped[int | None]
    status: Mapped[str] = mapped_column(String(20), default="ready")  # uploaded, processing, ready, failed
    processing_error: Mapped[str | None] = mapped_column(String(300))
    pages: Mapped[int] = mapped_column(default=0)
    text: Mapped[str] = mapped_column(Text, default="")
    folder: Mapped[str] = mapped_column(String(80), default="")
    tags: Mapped[list] = mapped_column(JSON, default=list)
    is_favorite: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now())
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=lambda: clock.now(), onupdate=lambda: clock.now())
    last_opened_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    @property
    def has_original(self) -> bool:
        return self.storage_key is not None
