"""The AI study workspace: answers and study material from the student's own documents."""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.core.errors import ApiError
from backend.app.models.learning import Subject
from backend.app.repositories import documents as repository
from backend.app.repositories import owned
from backend.app.schemas import workspace as schemas
from backend.app.schemas.documents import DocumentCategory
from backend.app.services import activity
from backend.app.services.ai import connect_gemini, reporting_ai_errors
from backend.app.services.documents import get_document
from services import study_assistant
from services.gemini_service import GeminiService
from services.pyq_engine import run_pyq_analysis

OFFLINE_RESULTS = 5
NOTES = ("concise_notes", "detailed_notes", "summary")


def _choose_documents(session: Session, owner_id: UUID, request: schemas.StudyRequest) -> dict:
    if request.document_id:
        document = get_document(session, owner_id, request.document_id)
        if document.status != "ready":
            raise ApiError(409, "not_ready", "This document has not been processed yet.")
        return {str(document.id): document}
    owned.check_subject(session, owner_id, request.subject_id)
    found = {str(d.id): d for d in repository.list_for_owner(session, owner_id) if request.subject_id in (None, d.subject_id)}
    return found


def _general(session: Session, owner_id: UUID, request: schemas.StudyRequest, api_key: str) -> schemas.StudyResponse:
    """Without documents, Gemini answers from general knowledge, and the reply says so."""
    if len(request.request) < 3:
        raise ApiError(422, "topic_needed", "Type a topic, or add a document first.")
    if not GeminiService(api_key).is_connected:
        raise ApiError(503, "ai_not_configured", "Add a document to search in it, or set GEMINI_API_KEY for the API to get answers without documents.")
    subject = owned.get(session, Subject, owner_id, request.subject_id, "Subject").name if request.subject_id else ""
    with reporting_ai_errors():
        text = study_assistant.write_general(connect_gemini(api_key), request.action, request.request, request.count, subject)
    return schemas.StudyResponse(mode="gemini", support="general", text=text, sources=[], subject_id=request.subject_id, document_id=None)


def study(session: Session, owner_id: UUID, request: schemas.StudyRequest, api_key: str) -> schemas.StudyResponse:
    documents = _choose_documents(session, owner_id, request) if request.use_documents else {}
    if not documents:
        return _general(session, owner_id, request, api_key)
    texts, names = {key: d.text for key, d in documents.items()}, {key: d.filename for key, d in documents.items()}
    scope = {"subject_id": request.subject_id, "document_id": request.document_id}

    def sources(numbered) -> list[schemas.StudySource]:
        return [schemas.StudySource(number=n, document_id=p.document, filename=names[p.document], page=p.page, excerpt=p.text[:600]) for n, p in numbered]

    passages = study_assistant.find_passages(texts, request.request) if request.request else []
    if not GeminiService(api_key).is_connected:
        if request.action == "ask":
            found = list(enumerate(passages[:OFFLINE_RESULTS], 1))
            text = ("Gemini is not set up, so this is a search result and not an answer. These passages match your words best."
                    if found else "Nothing in the chosen documents matches your words.")
            return schemas.StudyResponse(mode="search", support="partly" if found else "not_supported", text=text, sources=sources(found), **scope)
        if request.action == "exam_questions":
            return _repeated_questions(documents, request.count, scope)
    gemini = connect_gemini(api_key)
    # Other words may describe the same idea, so without a match the model sees an even selection and decides.
    passages = passages or study_assistant.sample_passages(texts)
    with reporting_ai_errors():
        reply = study_assistant.write(gemini, request.action, request.request, request.count, passages, names)
    if request.action in NOTES and reply.support != "not_supported":
        kind, item_id = ("document", request.document_id) if request.document_id else ("document", UUID(next(iter(documents))))
        activity.record(session, owner_id, "notes_generated", kind, item_id)
        session.commit()
    return schemas.StudyResponse(mode="gemini", support=reply.support, text=reply.text, sources=sources(reply.used), **scope)


def _repeated_questions(documents: dict, count: int, scope: dict) -> schemas.StudyResponse:
    """Without AI, the most important questions are the ones that past papers repeat."""
    papers = {key: {"text": d.text} for key, d in documents.items() if d.category == DocumentCategory.PYQ}
    found = run_pyq_analysis(papers)[:count]
    if not found:
        return schemas.StudyResponse(mode="analysis", support="not_supported", text="Add past papers here to find the questions they repeat.", sources=[], **scope)
    lines = [f"{i}. {q['question']} *(asked in {q['frequency']} of {len(papers)} papers)*" for i, q in enumerate(found, 1)]
    used = [
        schemas.StudySource(number=i, document_id=key, filename=documents[key].filename, page=None, excerpt=q["question"][:600])
        for i, q in enumerate(found, 1) for key in q["appeared_in"][:1]
    ]
    text = "Questions found in your past papers, most repeated first. No AI was used, and this does not predict the exam.\n\n" + "\n".join(lines)
    return schemas.StudyResponse(mode="analysis", support="supported", text=text, sources=used, **scope)
