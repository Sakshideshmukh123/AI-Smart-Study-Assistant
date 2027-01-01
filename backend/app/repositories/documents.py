"""Document queries. Every function needs the owner, so one user can never reach another's files."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, defer

from backend.app.models.document import Document
from backend.app.repositories.owned import has_tag, has_text


def add(session: Session, document: Document) -> Document:
    session.add(document)
    session.commit()
    return document


def list_for_owner(session: Session, owner_id: UUID, category: str | None = None) -> list[Document]:
    """Documents whose text can be used, newest first."""
    query = select(Document).where(Document.owner_id == owner_id, Document.status == "ready").order_by(Document.created_at.desc())
    if category:
        query = query.where(Document.category == category)
    return list(session.scalars(query))


SORTS = {
    "newest": [Document.created_at.desc()],
    "name": [func.lower(Document.filename), Document.created_at.desc()],
    "size": [func.coalesce(Document.file_size, 0).desc()],
    "recent": [Document.last_opened_at.is_(None), Document.last_opened_at.desc(), Document.created_at.desc()],
}


def search(
    session: Session, owner_id: UUID, *, category=None, q=None, subject_id=None, folder=None, tag=None, status=None, favorite=None,
    sort="newest", limit=None, offset=0,
) -> tuple[list[Document], int]:
    """Documents in any state, without their text, and how many match in total."""
    query = select(Document).where(Document.owner_id == owner_id)
    for column, value in ((Document.category, category), (Document.subject_id, subject_id), (Document.folder, folder), (Document.status, status)):
        if value is not None:
            query = query.where(column == value)
    if favorite:
        query = query.where(Document.is_favorite)
    if tag:
        query = query.where(has_tag(Document.tags, tag))
    if q:
        query = query.where(has_text(q, Document.filename, Document.folder))
    total = session.scalar(select(func.count()).select_from(query.with_only_columns(Document.id).subquery()))
    query = query.options(defer(Document.text)).order_by(*SORTS[sort], Document.id).limit(limit).offset(offset)
    return list(session.scalars(query)), total


def get_for_owner(session: Session, owner_id: UUID, document_id: UUID) -> Document | None:
    return session.scalar(select(Document).where(Document.id == document_id, Document.owner_id == owner_id))
