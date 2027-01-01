"""Routes for the signed-in user's own account, documents and question analysis."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from sqlalchemy.orm import Session

from backend.app.core.database import get_session
from backend.app.core.security import CurrentUser, get_current_user
from backend.app.repositories import documents as repository
from backend.app.schemas.documents import DocumentCategory, DocumentDetail, DocumentSummary, EvidenceMap, QuestionAnalysis
from backend.app.services import documents as service

router = APIRouter()
User = Annotated[CurrentUser, Depends(get_current_user)]
Db = Annotated[Session, Depends(get_session)]


@router.get("/me", tags=["account"])
def read_me(user: User) -> CurrentUser:
    return user


@router.post("/documents", status_code=201, tags=["documents"])
def upload_document(
    request: Request,
    user: User,
    session: Db,
    category: Annotated[DocumentCategory, Form()],
    file: Annotated[UploadFile, File()],
) -> DocumentSummary:
    max_pages = request.app.state.settings.max_pdf_pages
    return service.save_pdf(session, user.id, category, file.filename, file.file.read(), max_pages)


@router.get("/documents", tags=["documents"])
def list_documents(user: User, session: Db, category: DocumentCategory | None = None) -> list[DocumentSummary]:
    return repository.list_for_owner(session, user.id, category.value if category else None)


@router.get("/documents/{document_id}", tags=["documents"])
def read_document(document_id: UUID, user: User, session: Db) -> DocumentDetail:
    return service.get_document(session, user.id, document_id)


@router.delete("/documents/{document_id}", status_code=204, tags=["documents"])
def delete_document(document_id: UUID, user: User, session: Db) -> None:
    repository.delete(session, service.get_document(session, user.id, document_id))


@router.get("/analysis/questions", tags=["analysis"])
def analyse_questions(
    user: User, session: Db, min_papers: Annotated[int, Query(ge=1, le=100)] = 1
) -> QuestionAnalysis:
    return service.analyse_questions(session, user.id, min_papers)


@router.get("/analysis/evidence-map", tags=["analysis"])
def read_evidence_map(user: User, session: Db, use_quizzes: bool = True) -> EvidenceMap:
    """Turn `use_quizzes` off to judge the papers alone, as the faculty view does."""
    return service.evidence_map(session, user.id, use_quizzes)
