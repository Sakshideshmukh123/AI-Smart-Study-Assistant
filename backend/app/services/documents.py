"""Document rules: storing and reading uploads, and analysing question papers."""

import logging
from dataclasses import dataclass
from datetime import timedelta
from pathlib import PurePosixPath
from uuid import UUID

from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from backend.app.core import clock
from backend.app.core.errors import ApiError
from backend.app.models.activity import Bookmark
from backend.app.models.document import Document
from backend.app.models.learning import Topic
from backend.app.repositories import documents as repository
from backend.app.repositories import owned, quizzes
from backend.app.schemas.documents import (
    DocumentCategory, DocumentPatch, EvidenceMap, PaperReference, QuestionAnalysis, RepeatedQuestion, Wording,
)
from backend.app.services import activity
from backend.app.services.storage import FileStore
from services.evidence_map import build_evidence_map, document_topic, saved_topic
from services.mastery import topic_results
from services.pyq_engine import run_pyq_analysis
from services.text_extract import FILE_TYPES, UnreadableFile, check_signature, extract, file_type_of

logger = logging.getLogger(__name__)
STUCK_AFTER = timedelta(minutes=5)
ERROR_STATUS = {"too_many_pages": 413, "too_large": 413, "not_a_pdf": 415, "not_a_docx": 415, "not_text": 415}


def _safe_filename(name: str | None) -> str:
    base = PurePosixPath((name or "").replace("\\", "/")).name
    return "".join(ch for ch in base if ch.isprintable()).strip()[:255] or "document.pdf"


def _refuse(exc: UnreadableFile) -> ApiError:
    return ApiError(ERROR_STATUS.get(exc.code, 422), exc.code, str(exc))


def _add(session: Session, store: FileStore, content: bytes, **fields) -> Document:
    """Save the file, then its record. A file without a record would never be deleted."""
    key = store.save(fields["owner_id"], fields["file_type"], content)
    document = Document(storage_key=key, file_size=len(content), **fields)
    try:
        session.add(document)
        session.flush()
        activity.record(session, document.owner_id, "document_uploaded", "document", document.id)
        if document.status == "ready":
            activity.record(session, document.owner_id, "document_processed", "document", document.id)
        session.commit()
    except Exception:
        store.delete(key)
        raise
    return document


def save_pdf(
    session: Session, store: FileStore, owner_id: UUID, category: DocumentCategory, filename: str | None, content: bytes, max_pages: int
) -> Document:
    """Read a PDF while the caller waits, and refuse it if it cannot be used."""
    try:
        text, pages = extract(content, "pdf", max_pages)
    except UnreadableFile as exc:
        raise _refuse(exc) from exc
    return _add(session, store, content, owner_id=owner_id, category=category.value, filename=_safe_filename(filename), file_type="pdf", text=text, pages=pages)


def accept_upload(
    session: Session, store: FileStore, owner_id: UUID, category: DocumentCategory, filename: str | None, content: bytes,
    subject_id: UUID | None, folder: str,
) -> Document:
    """Check and store a file. process() reads its text afterwards."""
    name = _safe_filename(filename)
    file_type = file_type_of(name)
    if file_type not in FILE_TYPES:
        raise ApiError(415, "unsupported_type", "Upload a PDF, DOCX or TXT file.")
    if not content:
        raise ApiError(422, "empty_file", "This file is empty.")
    try:
        check_signature(content, file_type)
    except UnreadableFile as exc:
        raise _refuse(exc) from exc
    owned.check_subject(session, owner_id, subject_id)
    return _add(session, store, content, owner_id=owner_id, category=category.value, filename=name, file_type=file_type,
                subject_id=subject_id, folder=folder, status="uploaded")


def process(engine: Engine, store: FileStore, document_id: UUID, max_pages: int) -> None:
    """Read the text of a stored file. Runs after the upload reply, with its own database session."""
    with Session(engine) as session:
        document = session.get(Document, document_id)
        if document is None:
            return
        document.status, document.processing_error = "processing", None
        session.commit()
        file_type, key = document.file_type, document.storage_key
        try:
            text, pages, problem = *extract(store.read(key), file_type, max_pages), None
        except UnreadableFile as exc:
            text, pages, problem = "", 0, str(exc)
        except Exception:
            logger.exception("A document could not be processed")
            text, pages, problem = "", 0, "The file could not be read. Try again, or upload it again."
        session.expire_all()
        document = session.get(Document, document_id)
        if document is None:  # Deleted while it was being read.
            return
        document.text, document.pages, document.processing_error = text, pages, problem
        document.status = "failed" if problem else "ready"
        if not problem:
            activity.record(session, document.owner_id, "document_processed", "document", document.id)
        session.commit()


def prepare_retry(session: Session, owner_id: UUID, document_id: UUID) -> Document:
    document = get_document(session, owner_id, document_id)
    stuck = document.status in ("uploaded", "processing") and clock.now() - document.updated_at > STUCK_AFTER
    if document.status != "failed" and not stuck:
        raise ApiError(409, "not_failed", "This document does not need another try.")
    document.status, document.processing_error = "uploaded", None
    session.commit()
    return document


def get_document(session: Session, owner_id: UUID, document_id: UUID) -> Document:
    return owned.get(session, Document, owner_id, document_id, "Document")


def change(session: Session, owner_id: UUID, document_id: UUID, patch: DocumentPatch) -> Document:
    document = get_document(session, owner_id, document_id)
    changes = patch.changes()
    owned.check_subject(session, owner_id, changes.get("subject_id"))
    if "filename" in changes:
        # Renaming cannot change the type, because the content stays the same.
        name = _safe_filename(changes["filename"])
        changes["filename"] = name if file_type_of(name) == document.file_type else f"{name}.{document.file_type}"
    for name, value in changes.items():
        setattr(document, name, value)
    session.commit()
    return document


def remove(session: Session, store: FileStore, owner_id: UUID, document_id: UUID) -> None:
    """Delete the record with its extracted text, its bookmarks and the original file."""
    document = get_document(session, owner_id, document_id)
    key = document.storage_key
    session.execute(delete(Bookmark).where(Bookmark.owner_id == owner_id, Bookmark.resource_id == document_id))
    session.delete(document)
    session.commit()
    store.delete(key)


def _reference(document: Document) -> PaperReference:
    return PaperReference(id=document.id, filename=document.filename)


def analyse_questions(session: Session, owner_id: UUID, min_papers: int) -> QuestionAnalysis:
    papers = {str(p.id): p for p in repository.list_for_owner(session, owner_id, DocumentCategory.PYQ.value)}
    references = {key: _reference(p) for key, p in papers.items()}
    results = run_pyq_analysis({key: {"text": p.text, "pages": p.pages} for key, p in papers.items()})
    return QuestionAnalysis(
        total_papers=len(papers),
        questions=[
            RepeatedQuestion(
                question=result["question"],
                paper_count=result["frequency"],
                papers=[references[key] for key in sorted(result["appeared_in"])],
                wordings=[Wording(question=w["question"], paper=references[w["paper"]]) for w in result["wordings"]],
            )
            for result in results
            if result["frequency"] >= min_papers
        ],
    )


@dataclass
class TopicMap:
    """The evidence map together with the documents it was made from."""

    documents: dict[str, Document]
    counts: dict[DocumentCategory, int]
    topics: list[dict]
    unmatched_questions: list[dict]

    def with_references(self, evidence: list[dict]) -> list[dict]:
        return [{**item, "document": _reference(self.documents[item["document"]])} for item in evidence]


def _saved_topics(session: Session, owner_id: UUID, subject_id: UUID | None, documents: dict[str, Document], document_id: UUID | None) -> list:
    """Topics of the chosen subject, or of the subject of the chosen document. Its own syllabus file comes first."""
    if subject_id is None and document_id is not None:
        subject_id = next((d.subject_id for d in documents.values() if d.id == document_id), None)
    if subject_id is None or any(d.subject_id == subject_id and d.category == DocumentCategory.SYLLABUS for d in documents.values()):
        return []
    query = select(Topic).where(Topic.owner_id == owner_id, Topic.subject_id == subject_id, Topic.evidence_key.is_not(None)).order_by(Topic.position)
    return list({t.evidence_key: saved_topic(t.title, t.description, t.evidence_key) for t in session.scalars(query)}.values())


def load_topic_map(
    session: Session, owner_id: UUID, use_quizzes: bool = True, subject_id: UUID | None = None, document_id: UUID | None = None
) -> TopicMap:
    """Connect the owner's syllabus topics, past questions, notes and quiz results.

    With a subject, only its documents count. With a document, it is the only source of notes.
    A subject without a syllabus file uses the topics saved in it.
    """
    owned.check_subject(session, owner_id, subject_id)
    documents = {
        str(d.id): d for d in reversed(repository.list_for_owner(session, owner_id))
        if (subject_id is None or d.subject_id == subject_id)
        and (document_id is None or d.id == document_id or d.category != DocumentCategory.NOTES)
    }
    shelves = {
        category: {key: {"text": d.text} for key, d in documents.items() if d.category == category.value}
        for category in DocumentCategory
    }
    result = build_evidence_map(
        shelves[DocumentCategory.SYLLABUS], shelves[DocumentCategory.PYQ], shelves[DocumentCategory.NOTES],
        topic_results(quizzes.evidence(session, owner_id)) if use_quizzes else {}, _saved_topics(session, owner_id, subject_id, documents, document_id),
    )
    return TopicMap(documents, {c: len(s) for c, s in shelves.items()}, result["topics"], result["unmatched_questions"])


def quiz_topics(session: Session, owner_id: UUID, subject_id: UUID | None, document_id: UUID | None) -> list[dict]:
    """Topics for a quiz. Notes that match no syllabus topic are used as a topic of their own."""
    found = load_topic_map(session, owner_id, subject_id=subject_id, document_id=document_id)
    if any(t["passages"] for t in found.topics):
        return found.topics
    return found.topics + [
        document_topic(key, d.filename, d.text) for key, d in found.documents.items()
        if d.category == DocumentCategory.NOTES or d.id == document_id
    ]


def evidence_map(session: Session, owner_id: UUID, use_quizzes: bool, subject_id: UUID | None = None) -> EvidenceMap:
    found = load_topic_map(session, owner_id, use_quizzes, subject_id)
    return EvidenceMap(
        total_syllabi=found.counts[DocumentCategory.SYLLABUS],
        total_papers=found.counts[DocumentCategory.PYQ],
        total_notes=found.counts[DocumentCategory.NOTES],
        topics=[
            {
                **topic, "questions": found.with_references(topic["questions"]),
                "notes": found.with_references(topic["notes"]), "can_quiz": bool(topic["passages"]),
            }
            for topic in found.topics
        ],
        unmatched_questions=found.with_references(found.unmatched_questions),
    )
