"""Subjects and their topics."""

from collections import defaultdict
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core import clock
from backend.app.core.errors import ApiError
from backend.app.models.document import Document
from backend.app.models.learning import Subject, Topic
from backend.app.models.note import Note
from backend.app.models.quiz import Attempt, Quiz
from backend.app.repositories import owned, quizzes
from backend.app.schemas import learning as schemas
from backend.app.services import activity, goals
from backend.app.services.documents import get_document
from services.evidence_map import make_key, read_topics
from services.mastery import ENOUGH, NOT_TESTED, topic_results


def accuracy(answers: list[dict]) -> schemas.Accuracy:
    """Right answers out of all first answers. The level uses recent answers, as everywhere else in the app."""
    if not answers:
        return schemas.Accuracy(**NOT_TESTED, percent=None)
    correct = sum(a["correct"] for a in answers)
    level = topic_results([{**a, "topic": "all"} for a in answers])["all"]["level"]
    percent = round(100 * correct / len(answers)) if len(answers) >= ENOUGH else None
    return schemas.Accuracy(correct=correct, answered=len(answers), percent=percent, level=level)


def group_by(answers: list[dict], name: str) -> dict:
    groups = defaultdict(list)
    for answer in answers:
        groups[answer[name]].append(answer)
    return groups


def _counts(session: Session, column, *conditions) -> dict[UUID, int]:
    return dict(session.execute(select(column, func.count()).where(*conditions, column.is_not(None)).group_by(column)).all())


def listing(session: Session, owner_id: UUID, status: str | None = None, only: UUID | None = None) -> list[schemas.SubjectSummary]:
    query = select(Subject).where(Subject.owner_id == owner_id).order_by(func.lower(Subject.name))
    if status:
        query = query.where(Subject.status == status)
    if only:
        query = query.where(Subject.id == only)
    topics = _counts(session, Topic.subject_id, Topic.owner_id == owner_id)
    completed = _counts(session, Topic.subject_id, Topic.owner_id == owner_id, Topic.completed_at.is_not(None))
    documents = _counts(session, Document.subject_id, Document.owner_id == owner_id)
    notes = _counts(session, Note.subject_id, Note.owner_id == owner_id)
    attempts = _counts(session, Quiz.subject_id, Attempt.quiz_id == Quiz.id, Attempt.owner_id == owner_id, Attempt.status == "submitted")
    answers = group_by(quizzes.evidence(session, owner_id), "subject_id")
    return [
        schemas.SubjectSummary(
            **{name: getattr(s, name) for name in ("id", "name", "description", "priority", "target_date", "status", "created_at")},
            total_topics=topics.get(s.id, 0), completed_topics=completed.get(s.id, 0), documents=documents.get(s.id, 0), notes=notes.get(s.id, 0),
            assessments=attempts.get(s.id, 0), accuracy=accuracy(answers.get(s.id, [])),
        )
        for s in session.scalars(query)
    ]


def _topic_response(topic: Topic, answers: dict) -> schemas.TopicResponse:
    fields = {name: getattr(topic, name) for name in ("id", "title", "description", "evidence_key", "completed_at")}
    return schemas.TopicResponse(**fields, accuracy=accuracy(answers.get(topic.evidence_key, []) if topic.evidence_key else []))


def topics_of(session: Session, owner_id: UUID, subject_id: UUID) -> list[Topic]:
    query = select(Topic).where(Topic.owner_id == owner_id, Topic.subject_id == subject_id).order_by(Topic.position, Topic.created_at)
    return list(session.scalars(query))


def detail(session: Session, owner_id: UUID, subject_id: UUID) -> schemas.SubjectDetail:
    owned.get(session, Subject, owner_id, subject_id, "Subject")
    answers = group_by(quizzes.evidence(session, owner_id), "topic")
    topics = [_topic_response(topic, answers) for topic in topics_of(session, owner_id, subject_id)]
    return schemas.SubjectDetail(**listing(session, owner_id, only=subject_id)[0].model_dump(), topics=topics)


def _new_topic(subject: Subject, request: schemas.TopicRequest, position: int) -> Topic:
    """The key holds the subject, because two subjects can have a topic with the same name."""
    key = make_key(f"{subject.name} {request.title}") or None
    return Topic(owner_id=subject.owner_id, subject_id=subject.id, position=position, evidence_key=key, **request.model_dump())


def create(session: Session, owner_id: UUID, request: schemas.SubjectRequest) -> schemas.SubjectSummary:
    subject = Subject(owner_id=owner_id, **request.model_dump(exclude={"topics"}))
    session.add(subject)
    session.flush()
    session.add_all(_new_topic(subject, topic, i) for i, topic in enumerate(request.topics))
    session.commit()
    return listing(session, owner_id, only=subject.id)[0]


def change(session: Session, owner_id: UUID, subject_id: UUID, patch: schemas.SubjectPatch) -> schemas.SubjectSummary:
    subject = owned.get(session, Subject, owner_id, subject_id, "Subject")
    for name, value in patch.changes().items():
        setattr(subject, name, value)
    session.commit()
    return listing(session, owner_id, only=subject_id)[0]


def remove(session: Session, owner_id: UUID, subject_id: UUID) -> None:
    """Delete the subject and its topics. Documents, notes, tasks and results stay, without a subject."""
    session.delete(owned.get(session, Subject, owner_id, subject_id, "Subject"))
    session.commit()
    goals.sync(session, owner_id)


def add_topic(session: Session, owner_id: UUID, subject_id: UUID, request: schemas.TopicRequest) -> schemas.TopicResponse:
    subject = owned.get(session, Subject, owner_id, subject_id, "Subject")
    topic = _new_topic(subject, request, len(topics_of(session, owner_id, subject_id)))
    session.add(topic)
    session.commit()
    return _topic_response(topic, group_by(quizzes.evidence(session, owner_id), "topic"))


def import_topics(session: Session, owner_id: UUID, subject_id: UUID, document_id: UUID) -> int:
    """Add the topics of a syllabus that the subject does not have yet. They link to quiz results by their key."""
    owned.check_subject(session, owner_id, subject_id)
    document = get_document(session, owner_id, document_id)
    if document.status != "ready":
        raise ApiError(409, "not_ready", "This document has not been processed yet.")
    found = read_topics({"syllabus": {"text": document.text}})
    if not found:
        raise ApiError(422, "no_topics", "No topics were found. The syllabus needs headings such as “Unit 1” or bullet points.")
    existing = topics_of(session, owner_id, subject_id)
    known = {t.evidence_key for t in existing}
    new = [t for t in found if t.key not in known]
    session.add_all(
        Topic(owner_id=owner_id, subject_id=subject_id, title=t.title[:300], description=t.unit, evidence_key=t.key, position=len(existing) + i)
        for i, t in enumerate(new)
    )
    session.commit()
    return len(new)


def change_topic(session: Session, owner_id: UUID, topic_id: UUID, patch: schemas.TopicPatch) -> schemas.TopicResponse:
    topic, changes = owned.get(session, Topic, owner_id, topic_id, "Topic"), patch.changes()
    completed = changes.pop("is_completed", None)
    for name, value in changes.items():
        setattr(topic, name, value)
    if completed and not activity.was_recorded(session, owner_id, "topic_completed", topic.id):
        activity.record(session, owner_id, "topic_completed", "topic", topic.id)
    if completed is not None:
        topic.completed_at = (topic.completed_at or clock.now()) if completed else None
    session.commit()
    goals.sync(session, owner_id)
    return _topic_response(topic, group_by(quizzes.evidence(session, owner_id), "topic"))


def remove_topic(session: Session, owner_id: UUID, topic_id: UUID) -> None:
    session.delete(owned.get(session, Topic, owner_id, topic_id, "Topic"))
    session.commit()
    goals.sync(session, owner_id)
