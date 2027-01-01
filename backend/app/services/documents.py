"""Document rules: reading uploads and analysing question papers."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePosixPath
from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.core.errors import ApiError
from backend.app.models.document import Document
from backend.app.repositories import documents as repository
from backend.app.repositories import quizzes
from backend.app.schemas.documents import DocumentCategory, EvidenceMap, PaperReference, QuestionAnalysis, RepeatedQuestion, Wording
from services.evidence_map import build_evidence_map
from services.mastery import topic_results
from services.pdf_parser import PdfTooLongError, contains_text, extract_pdf_pages
from services.pyq_engine import run_pyq_analysis


def _safe_filename(name: str | None) -> str:
    base = PurePosixPath((name or "").replace("\\", "/")).name
    return "".join(ch for ch in base if ch.isprintable()).strip()[:255] or "document.pdf"


def save_pdf(
    session: Session, owner_id: UUID, category: DocumentCategory, filename: str | None, content: bytes, max_pages: int
) -> Document:
    if not content.startswith(b"%PDF-"):
        raise ApiError(415, "not_a_pdf", "Upload a PDF file.")
    try:
        text, pages = extract_pdf_pages(BytesIO(content), max_pages=max_pages)
    except PdfTooLongError as exc:
        raise ApiError(413, "too_many_pages", str(exc)) from exc
    except Exception as exc:  # pypdf raises many error types for damaged or locked files
        raise ApiError(422, "unreadable_pdf", "This PDF is damaged or password protected.") from exc
    if not contains_text(text):
        raise ApiError(422, "no_text", "This PDF has no readable text. Scanned documents are not supported yet.")

    # PostgreSQL rejects NUL characters and broken Unicode, which some PDFs contain.
    text = text.replace("\x00", "").encode("utf-8", "replace").decode("utf-8")
    return repository.add(
        session,
        Document(owner_id=owner_id, category=category.value, filename=_safe_filename(filename), pages=pages, text=text),
    )


def get_document(session: Session, owner_id: UUID, document_id: UUID) -> Document:
    document = repository.get_for_owner(session, owner_id, document_id)
    if document is None:
        # The same answer for "missing" and "someone else's", so ids reveal nothing.
        raise ApiError(404, "not_found", "Document not found.")
    return document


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


def load_topic_map(session: Session, owner_id: UUID, use_quizzes: bool = True) -> TopicMap:
    """Connect the owner's syllabus topics, past questions, notes and quiz results."""
    documents = {str(d.id): d for d in reversed(repository.list_for_owner(session, owner_id))}
    shelves = {
        category: {key: {"text": d.text} for key, d in documents.items() if d.category == category.value}
        for category in DocumentCategory
    }
    result = build_evidence_map(
        shelves[DocumentCategory.SYLLABUS], shelves[DocumentCategory.PYQ], shelves[DocumentCategory.NOTES],
        topic_results(quizzes.answers_for_owner(session, owner_id)) if use_quizzes else {},
    )
    return TopicMap(documents, {c: len(s) for c, s in shelves.items()}, result["topics"], result["unmatched_questions"])


def evidence_map(session: Session, owner_id: UUID, use_quizzes: bool) -> EvidenceMap:
    found = load_topic_map(session, owner_id, use_quizzes)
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
