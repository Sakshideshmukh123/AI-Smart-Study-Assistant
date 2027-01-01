"""Saved resources. A bookmark shows the current name of its item, and only the owner's items can be saved."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.errors import ApiError
from backend.app.models.activity import Bookmark
from backend.app.models.document import Document
from backend.app.models.note import Note
from backend.app.models.quiz import Attempt, Quiz
from backend.app.repositories import owned, quizzes
from backend.app.schemas import workspace as schemas
from backend.app.services import activity

KINDS = {"document": "document", "note": "note", "explanation": "note", "concept": "note"}


def _latest_attempts(session: Session, owner_id: UUID, quiz_ids: set[UUID]) -> dict[UUID, UUID]:
    query = select(Attempt.quiz_id, Attempt.id).where(
        Attempt.owner_id == owner_id, Attempt.status == "submitted", Attempt.quiz_id.in_(quiz_ids)
    ).order_by(Attempt.submitted_at)
    return dict(session.execute(query).all())


def _responses(session: Session, owner_id: UUID, rows: list[Bookmark]) -> list[schemas.BookmarkResponse]:
    linked = [b for b in rows if b.resource_id and b.resource_type in KINDS]
    names = activity.titles(session, owner_id, [(KINDS[b.resource_type], b.resource_id) for b in linked])
    attempts = _latest_attempts(session, owner_id, {b.resource_id for b in rows if b.position is not None})
    return [
        schemas.BookmarkResponse(
            **{name: getattr(b, name) for name in ("id", "resource_type", "resource_id", "content", "annotation", "subject_id", "created_at")},
            title=names.get((KINDS.get(b.resource_type), b.resource_id)) or b.title,
            attempt_id=attempts.get(b.resource_id) if b.position is not None else None,
        )
        for b in rows
    ]


def listing(session: Session, owner_id: UUID, q: str | None, kind: str | None, subject_id: UUID | None, page: int, size: int) -> dict:
    query = select(Bookmark).where(Bookmark.owner_id == owner_id).order_by(Bookmark.created_at.desc(), Bookmark.id)
    if q:
        query = query.where(owned.has_text(q, Bookmark.title, Bookmark.content, Bookmark.annotation))
    if kind:
        query = query.where(Bookmark.resource_type == kind)
    if subject_id:
        query = query.where(Bookmark.subject_id == subject_id)
    found = owned.page(session, query, page, size)
    return {**found, "items": _responses(session, owner_id, found["items"])}


def create(session: Session, owner_id: UUID, request: schemas.BookmarkRequest) -> schemas.BookmarkResponse:
    """Save an item. Saving the same item twice returns the first bookmark."""
    owned.check_subject(session, owner_id, request.subject_id)
    fields = request.model_dump()
    if request.resource_id:
        if request.resource_type in ("question", "mistake"):
            quiz = owned.get(session, Quiz, owner_id, request.resource_id, "Assessment")
            if request.position >= len(quiz.questions):
                raise ApiError(404, "not_found", "Question not found.")
            if not quizzes.is_submitted(session, owner_id, quiz.id):
                raise ApiError(409, "not_submitted", "Submit the assessment before you save its questions.")
            question = quiz.questions[request.position]
            fields |= {"title": question["question"][:300], "subject_id": request.subject_id or quiz.subject_id,
                       "content": f"Answer: {question['options'][question['answer']]}\n\n{question['explanation']}"}
        else:
            model = {"document": Document, "note": Note}[KINDS[request.resource_type]]
            item = owned.get(session, model, owner_id, request.resource_id, model.__name__)
            fields |= {"position": None, "title": item.filename if model is Document else item.title, "subject_id": request.subject_id or item.subject_id}
        saved = session.scalar(select(Bookmark).where(
            Bookmark.owner_id == owner_id, Bookmark.resource_type == request.resource_type, Bookmark.resource_id == request.resource_id,
            Bookmark.position.is_not_distinct_from(fields["position"]),
        ))
        if saved:
            return _responses(session, owner_id, [saved])[0]
    bookmark = Bookmark(owner_id=owner_id, **fields)
    session.add(bookmark)
    session.commit()
    return _responses(session, owner_id, [bookmark])[0]


def change(session: Session, owner_id: UUID, bookmark_id: UUID, patch: schemas.BookmarkPatch) -> schemas.BookmarkResponse:
    bookmark, changes = owned.get(session, Bookmark, owner_id, bookmark_id, "Bookmark"), patch.changes()
    owned.check_subject(session, owner_id, changes.get("subject_id"))
    for name, value in changes.items():
        setattr(bookmark, name, value)
    session.commit()
    return _responses(session, owner_id, [bookmark])[0]


def remove(session: Session, owner_id: UUID, bookmark_id: UUID) -> None:
    session.delete(owned.get(session, Bookmark, owner_id, bookmark_id, "Bookmark"))
    session.commit()
