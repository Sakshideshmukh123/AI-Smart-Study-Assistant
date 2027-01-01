"""Smart notes."""

import re
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.core import clock
from backend.app.core.errors import ApiError
from backend.app.models.activity import Bookmark
from backend.app.models.document import Document
from backend.app.models.note import Note
from backend.app.repositories import owned
from backend.app.schemas import workspace as schemas
from backend.app.services import activity
from services.report_generator import generate_note_pdf


def listing(
    session: Session, owner_id: UUID, q: str | None, subject_id: UUID | None, tag: str | None, favorite: bool, origin: str | None, page: int, size: int
) -> dict:
    query = select(Note).where(Note.owner_id == owner_id).order_by(Note.is_pinned.desc(), Note.updated_at.desc(), Note.id)
    if q:
        query = query.where(owned.has_text(q, Note.title, Note.content))
    if subject_id:
        query = query.where(Note.subject_id == subject_id)
    if tag:
        query = query.where(owned.has_tag(Note.tags, tag))
    if favorite:
        query = query.where(Note.is_favorite)
    if origin:
        query = query.where(Note.origin == origin)
    return owned.page(session, query, page, size)


def create(session: Session, owner_id: UUID, request: schemas.NoteRequest) -> Note:
    owned.check_subject(session, owner_id, request.subject_id)
    for document_id in {request.source_document_id, *(s.document_id for s in request.sources)} - {None}:
        owned.get(session, Document, owner_id, document_id, "Document")
    note = Note(owner_id=owner_id, **request.model_dump(exclude={"sources"}), sources=[s.model_dump(mode="json") for s in request.sources])
    session.add(note)
    session.flush()
    activity.record(session, owner_id, "note_saved", "note", note.id)
    session.commit()
    return note


def change(session: Session, owner_id: UUID, note_id: UUID, patch: schemas.NotePatch) -> Note:
    note, changes = owned.get(session, Note, owner_id, note_id, "Note"), patch.changes()
    owned.check_subject(session, owner_id, changes.get("subject_id"))
    for name, value in changes.items():
        setattr(note, name, value)
    if not changes.keys() <= {"is_pinned", "is_favorite"}:
        note.updated_at = clock.now()  # Pinning is not an edit, so it does not change the order.
    session.commit()
    return note


def remove(session: Session, owner_id: UUID, note_id: UUID) -> None:
    note = owned.get(session, Note, owner_id, note_id, "Note")
    session.execute(delete(Bookmark).where(Bookmark.owner_id == owner_id, Bookmark.resource_id == note_id))
    session.delete(note)
    session.commit()


def export(session: Session, owner_id: UUID, note_id: UUID, kind: str) -> tuple[str, str, bytes]:
    """Return (file name, media type, content)."""
    note = owned.get(session, Note, owner_id, note_id, "Note")
    name = re.sub(r"[^\w\- ]", "", note.title).strip()[:80] or "note"
    sources = [f"{s['filename']}, page {s['page']}" if s.get("page") else s["filename"] for s in note.sources]
    if kind == "pdf":
        try:
            return f"{name}.pdf", "application/pdf", generate_note_pdf(note.title, note.content, sources)
        except ValueError as exc:
            raise ApiError(422, "pdf_characters", "PDF export supports only Latin letters today. Export this note as Markdown instead.") from exc
    listed = "\n\n## Sources\n\n" + "\n".join(f"- {s}" for s in sources) if sources else ""
    return f"{name}.md", "text/markdown; charset=utf-8", f"# {note.title}\n\n{note.content}{listed}\n".encode()
