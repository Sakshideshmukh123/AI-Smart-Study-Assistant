"""Quiz and attempt queries. Every function needs the owner, so one user can never reach another's quizzes."""

from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from backend.app.core import clock
from backend.app.models.document import Document
from backend.app.models.quiz import Attempt, Quiz, Response


def add(session: Session, quiz: Quiz) -> Quiz:
    session.add(quiz)
    session.commit()
    return quiz


def _attempts(owner_id: UUID):
    return select(Attempt).join(Quiz).where(Attempt.owner_id == owner_id, Quiz.owner_id == owner_id)


def is_submitted(session: Session, owner_id: UUID, quiz_id: UUID) -> bool:
    query = _attempts(owner_id).where(Attempt.quiz_id == quiz_id, Attempt.status == "submitted")
    return session.scalar(query.limit(1)) is not None


def open_attempt(session: Session, owner_id: UUID, quiz: Quiz) -> Attempt:
    """The attempt in progress, or a new one."""
    quiz_id = quiz.id
    query = _attempts(owner_id).where(Attempt.quiz_id == quiz_id, Attempt.status == "in_progress")
    if found := session.scalar(query):
        return found
    attempt = Attempt(owner_id=owner_id, quiz_id=quiz_id, total_marks=len(quiz.questions), is_retry=is_submitted(session, owner_id, quiz_id))
    session.add(attempt)
    try:
        session.commit()
    except IntegrityError:  # Another request opened it at the same moment.
        session.rollback()
        return session.scalar(query)
    return attempt


def submit(session: Session, attempt: Attempt, answers: list[int | None]) -> bool:
    """Mark and save the answers once. False when the attempt was already submitted, even by a request at the same moment."""
    now = clock.now()
    responses = [
        Response(
            attempt_id=attempt.id, position=position, topic=question["topic"][:200], topic_title=question["topic_title"][:300],
            submitted_answer=answer, is_correct=answer == question["answer"], awarded_marks=int(answer == question["answer"]),
        )
        for position, (question, answer) in enumerate(zip(attempt.quiz.questions, answers))
    ]
    result = session.execute(
        update(Attempt).where(Attempt.id == attempt.id, Attempt.status == "in_progress").values(
            status="submitted", submitted_at=now, score=sum(r.awarded_marks for r in responses),
            duration_seconds=max(0, round((now - attempt.started_at).total_seconds())),
        )
    )
    if result.rowcount != 1:
        session.rollback()
        return False
    session.add_all(responses)
    session.commit()
    session.refresh(attempt)
    return True


def submitted_attempts(session: Session, owner_id: UUID, first_only: bool = False) -> list[Attempt]:
    """Finished attempts with their quiz, oldest first."""
    query = _attempts(owner_id).where(Attempt.status == "submitted").options(joinedload(Attempt.quiz)).order_by(Attempt.submitted_at)
    if first_only:
        query = query.where(Attempt.is_retry.is_(False))
    return list(session.scalars(query))


def evidence(session: Session, owner_id: UUID) -> list[dict]:
    """Every answer that says something about what the student knows, oldest first.

    Retries are left out, because the correct answers were already shown. In a quiz without
    a subject, each answer belongs to the subject of the document behind its question.
    """
    rows = session.execute(select(Document.id, Document.subject_id).where(Document.owner_id == owner_id))
    subject_of = {str(document_id): subject_id for document_id, subject_id in rows}
    query = (
        select(Response.topic, Response.topic_title, Response.is_correct, Response.position, Quiz.subject_id, Quiz.questions, Attempt.submitted_at)
        .join(Attempt, Response.attempt_id == Attempt.id).join(Quiz, Attempt.quiz_id == Quiz.id)
        .where(Attempt.owner_id == owner_id, Attempt.status == "submitted", Attempt.is_retry.is_(False))
        .order_by(Attempt.submitted_at, Response.position)
    )
    return [
        {"topic": r.topic, "title": r.topic_title, "correct": r.is_correct, "at": r.submitted_at,
         "subject_id": r.subject_id or subject_of.get(str(r.questions[r.position].get("document")))}
        for r in session.execute(query)
    ]
