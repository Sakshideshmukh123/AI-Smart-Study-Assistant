"""Routes for the signed-in user's own account, documents and question analysis."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, File, Form, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse

from backend.app.api.deps import Db, Search, Store, User
from backend.app.core import clock
from backend.app.core.errors import ApiError
from backend.app.core.security import CurrentUser
from backend.app.repositories import documents as repository
from backend.app.schemas.documents import (
    DocumentCategory, DocumentDetail, DocumentPatch, DocumentStatus, DocumentSummary, EvidenceMap, QuestionAnalysis,
)
from backend.app.services import documents as service

router = APIRouter()
MEDIA_TYPES = {
    "pdf": "application/pdf", "txt": "text/plain; charset=utf-8",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@router.get("/me", tags=["account"])
def read_me(user: User) -> CurrentUser:
    return user


@router.post("/documents", status_code=201, tags=["documents"])
def upload_document(
    request: Request,
    user: User,
    session: Db,
    store: Store,
    category: Annotated[DocumentCategory, Form()],
    file: Annotated[UploadFile, File()],
) -> DocumentSummary:
    """Upload a PDF and wait until it is read. A PDF that cannot be used is refused and not kept."""
    max_pages = request.app.state.settings.max_pdf_pages
    return service.save_pdf(session, store, user.id, category, file.filename, file.file.read(), max_pages)


@router.post("/documents/upload", status_code=202, tags=["documents"])
def upload_in_background(
    request: Request,
    tasks: BackgroundTasks,
    user: User,
    session: Db,
    store: Store,
    category: Annotated[DocumentCategory, Form()],
    file: Annotated[UploadFile, File()],
    subject_id: Annotated[UUID | None, Form()] = None,
    folder: Annotated[str, Form(max_length=80)] = "",
) -> DocumentSummary:
    """Upload a PDF, DOCX or TXT file. Its status changes from uploaded to processing, and then to ready or failed."""
    document = service.accept_upload(session, store, user.id, category, file.filename, file.file.read(), subject_id, folder.strip())
    state = request.app.state
    tasks.add_task(service.process, state.engine, store, document.id, state.settings.max_pdf_pages)
    return DocumentSummary.model_validate(document)


@router.post("/documents/{document_id}/process", status_code=202, tags=["documents"])
def process_again(document_id: UUID, request: Request, tasks: BackgroundTasks, user: User, session: Db, store: Store) -> DocumentSummary:
    """Try a failed document again."""
    document = service.prepare_retry(session, user.id, document_id)
    state = request.app.state
    tasks.add_task(service.process, state.engine, store, document.id, state.settings.max_pdf_pages)
    return DocumentSummary.model_validate(document)


@router.get("/documents", tags=["documents"])
def list_documents(
    user: User, session: Db, response: Response,
    category: DocumentCategory | None = None, q: Search = None, subject_id: UUID | None = None, folder: str | None = None,
    tag: str | None = None, status: DocumentStatus | None = None, favorite: bool = False,
    sort: Literal["newest", "name", "size", "recent"] = "newest",
    limit: Annotated[int | None, Query(ge=1, le=100)] = None, offset: Annotated[int, Query(ge=0)] = 0,
) -> list[DocumentSummary]:
    """The user's documents. The X-Total-Count header says how many match, for pagination."""
    items, total = repository.search(
        session, user.id, category=category, q=q, subject_id=subject_id, folder=folder, tag=tag, status=status, favorite=favorite,
        sort=sort, limit=limit, offset=offset,
    )
    response.headers["X-Total-Count"] = str(total)
    return items


@router.get("/documents/{document_id}", tags=["documents"])
def read_document(document_id: UUID, user: User, session: Db) -> DocumentDetail:
    document = service.get_document(session, user.id, document_id)
    document.last_opened_at = clock.now()
    session.commit()
    return document


@router.get("/documents/{document_id}/file", tags=["documents"])
def download_document(document_id: UUID, user: User, session: Db, store: Store) -> FileResponse:
    """The original file. It is always sent as a download, so its content never runs as part of this website."""
    document = service.get_document(session, user.id, document_id)
    if not document.storage_key or not store.path(document.storage_key).is_file():
        raise ApiError(404, "no_original", "The original file was not kept. Its text is still available.")
    return FileResponse(
        store.path(document.storage_key), media_type=MEDIA_TYPES[document.file_type], filename=document.filename,
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )


@router.patch("/documents/{document_id}", tags=["documents"])
def change_document(document_id: UUID, body: DocumentPatch, user: User, session: Db) -> DocumentSummary:
    return service.change(session, user.id, document_id, body)


@router.delete("/documents/{document_id}", status_code=204, tags=["documents"])
def delete_document(document_id: UUID, user: User, session: Db, store: Store) -> None:
    service.remove(session, store, user.id, document_id)


@router.get("/analysis/questions", tags=["analysis"])
def analyse_questions(
    user: User, session: Db, min_papers: Annotated[int, Query(ge=1, le=100)] = 1
) -> QuestionAnalysis:
    return service.analyse_questions(session, user.id, min_papers)


@router.get("/analysis/evidence-map", tags=["analysis"])
def read_evidence_map(user: User, session: Db, use_quizzes: bool = True, subject_id: UUID | None = None) -> EvidenceMap:
    """Turn `use_quizzes` off to judge the papers alone, as the faculty view does. With a subject, only its documents and topics count."""
    return service.evidence_map(session, user.id, use_quizzes, subject_id)
