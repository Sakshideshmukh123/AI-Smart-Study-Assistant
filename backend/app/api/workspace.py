"""Routes for the dashboard, analytics, notes, bookmarks, recommendations and the AI workspace. Students only."""

from typing import Annotated, Literal
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response
from pydantic import AwareDatetime
from sqlalchemy import select

from backend.app.api.deps import Db, PageNumber, PageSize, Search, Student
from backend.app.core.rate_limit import limit_ai
from backend.app.models.activity import Activity
from backend.app.models.note import Note
from backend.app.repositories import owned
from backend.app.schemas import workspace as schemas
from backend.app.schemas.common import Page
from backend.app.services import activity, analytics, assistant, bookmarks, notes, recommendations

router = APIRouter()


@router.get("/student/dashboard", tags=["student"])
def read_dashboard(user: Student, session: Db) -> schemas.Dashboard:
    return analytics.dashboard(session, user)


@router.get("/student/analytics", tags=["student"])
def read_analytics(user: Student, session: Db) -> schemas.Analytics:
    return analytics.analytics(session, user.id)


@router.get("/student/activities", tags=["student"])
def list_activities(
    user: Student, session: Db, activity_type: schemas.ActivityType | None = None, start: AwareDatetime | None = None, end: AwareDatetime | None = None,
    page: PageNumber = 1, page_size: PageSize = 20,
) -> Page[schemas.ActivityResponse]:
    query = select(Activity).where(Activity.owner_id == user.id).order_by(Activity.created_at.desc(), Activity.id)
    if activity_type:
        query = query.where(Activity.activity_type == activity_type)
    if start:
        query = query.where(Activity.created_at >= start)
    if end:
        query = query.where(Activity.created_at < end)
    found = owned.page(session, query, page, page_size)
    return {**found, "items": activity.describe(session, user.id, found["items"])}


@router.post("/study/generate", tags=["AI workspace"])
def generate(body: schemas.StudyRequest, request: Request, user: Student, session: Db) -> schemas.StudyResponse:
    """Answer a question or write study material from the student's own documents."""
    limit_ai(request, user.id)
    return assistant.study(session, user.id, body, request.app.state.settings.gemini_api_key)


# --- Notes ---

@router.get("/notes", tags=["notes"])
def list_notes(
    user: Student, session: Db, q: Search = None, subject_id: UUID | None = None, tag: str | None = None, favorite: bool = False,
    origin: Literal["manual", "ai"] | None = None, page: PageNumber = 1, page_size: PageSize = 20,
) -> Page[schemas.NoteResponse]:
    return notes.listing(session, user.id, q, subject_id, tag, favorite, origin, page, page_size)


@router.post("/notes", status_code=201, tags=["notes"])
def create_note(body: schemas.NoteRequest, user: Student, session: Db) -> schemas.NoteResponse:
    return notes.create(session, user.id, body)


@router.get("/notes/{note_id}", tags=["notes"])
def read_note(note_id: UUID, user: Student, session: Db) -> schemas.NoteResponse:
    return owned.get(session, Note, user.id, note_id, "Note")


@router.patch("/notes/{note_id}", tags=["notes"])
def change_note(note_id: UUID, body: schemas.NotePatch, user: Student, session: Db) -> schemas.NoteResponse:
    return notes.change(session, user.id, note_id, body)


@router.delete("/notes/{note_id}", status_code=204, tags=["notes"])
def delete_note(note_id: UUID, user: Student, session: Db) -> None:
    notes.remove(session, user.id, note_id)


@router.get("/notes/{note_id}/export", tags=["notes"])
def export_note(note_id: UUID, user: Student, session: Db, format: Literal["md", "pdf"] = "md") -> Response:
    name, media_type, content = notes.export(session, user.id, note_id, format)
    return Response(content, media_type=media_type, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}", "X-Content-Type-Options": "nosniff"})


# --- Bookmarks ---

@router.get("/bookmarks", tags=["bookmarks"])
def list_bookmarks(
    user: Student, session: Db, q: Search = None, resource_type: schemas.BookmarkType | None = None, subject_id: UUID | None = None,
    page: PageNumber = 1, page_size: PageSize = 20,
) -> Page[schemas.BookmarkResponse]:
    return bookmarks.listing(session, user.id, q, resource_type, subject_id, page, page_size)


@router.post("/bookmarks", status_code=201, tags=["bookmarks"])
def create_bookmark(body: schemas.BookmarkRequest, user: Student, session: Db) -> schemas.BookmarkResponse:
    return bookmarks.create(session, user.id, body)


@router.patch("/bookmarks/{bookmark_id}", tags=["bookmarks"])
def change_bookmark(bookmark_id: UUID, body: schemas.BookmarkPatch, user: Student, session: Db) -> schemas.BookmarkResponse:
    return bookmarks.change(session, user.id, bookmark_id, body)


@router.delete("/bookmarks/{bookmark_id}", status_code=204, tags=["bookmarks"])
def delete_bookmark(bookmark_id: UUID, user: Student, session: Db) -> None:
    bookmarks.remove(session, user.id, bookmark_id)


# --- Recommendations ---

@router.get("/recommendations", tags=["recommendations"])
def list_recommendations(
    user: Student, session: Db,
    status: Annotated[list[Literal["active", "accepted", "dismissed", "completed", "expired"]], Query()] = ["active", "accepted"],
) -> list[schemas.RecommendationResponse]:
    return recommendations.listing(session, user.id, status)


@router.patch("/recommendations/{item_id}", tags=["recommendations"])
def change_recommendation(item_id: UUID, body: schemas.RecommendationPatch, user: Student, session: Db) -> schemas.RecommendationResponse:
    return recommendations.set_status(session, user.id, item_id, body.status)
