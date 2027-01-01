"""Document queries. Every function needs the owner, so one user can never reach another's files."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.document import Document


def add(session: Session, document: Document) -> Document:
    session.add(document)
    session.commit()
    return document


def list_for_owner(session: Session, owner_id: UUID, category: str | None = None) -> list[Document]:
    query = select(Document).where(Document.owner_id == owner_id).order_by(Document.created_at.desc())
    if category:
        query = query.where(Document.category == category)
    return list(session.scalars(query))


def get_for_owner(session: Session, owner_id: UUID, document_id: UUID) -> Document | None:
    return session.scalar(select(Document).where(Document.id == document_id, Document.owner_id == owner_id))


def delete(session: Session, document: Document) -> None:
    session.delete(document)
    session.commit()
