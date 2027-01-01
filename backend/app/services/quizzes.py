"""Creates, marks and summarises practice quizzes."""

import secrets
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from backend.app.core.errors import ApiError
from backend.app.models.quiz import Attempt, Quiz, Response
from backend.app.repositories import owned
from backend.app.repositories import documents as document_repository
from backend.app.repositories import quizzes as repository
from backend.app.schemas import quizzes as schemas
from backend.app.services import activity, goals
from backend.app.services.ai import connect_gemini, reporting_ai_errors
from backend.app.services.documents import get_document, quiz_topics
from services.mastery import topic_results
from services.quiz_builder import build_quiz, write_quiz


def percent(part: int, whole: int) -> int:
    return round(100 * part / whole) if whole else 0


def to_response(quiz: Quiz) -> schemas.QuizResponse:
    return schemas.QuizResponse(id=quiz.id, title=quiz.title, mode=quiz.mode, questions=quiz.questions)


def title_for(questions: list[dict]) -> str:
    names = list(dict.fromkeys(q["topic_title"] for q in questions))
    more = f" and {len(names) - 1} more" if len(names) > 1 else ""
    return f"{names[0][:150]}{more}"


def create(session: Session, owner_id: UUID, request: schemas.QuizRequest, api_key: str) -> schemas.QuizResponse:
    owned.check_subject(session, owner_id, request.subject_id)
    subject_id = request.subject_id
    if request.document_id:
        document = get_document(session, owner_id, request.document_id)
        if document.status != "ready":
            raise ApiError(409, "not_ready", "This document has not been processed yet.")
        subject_id = subject_id or document.subject_id
    # Without a chosen document, `request.subject_id` decides which files are used.
    topics = quiz_topics(session, owner_id, None if request.document_id else request.subject_id, request.document_id)
    if request.topic and request.topic not in {t["key"] for t in topics}:
        raise ApiError(404, "topic_not_found", "This topic is not in your syllabus.")
    if request.use_ai:
        gemini = connect_gemini(api_key)
        with reporting_ai_errors():
            questions = write_quiz(gemini, topics, request.topic, request.count)
    else:
        questions = build_quiz(topics, request.topic, request.count, seed=secrets.randbits(32))
    if not questions:
        raise ApiError(422, "not_enough_notes", "Your notes do not have enough about this yet. Add a syllabus and notes that explain the topic.")
    mode = "gemini" if request.use_ai else "notes"
    quiz = Quiz(owner_id=owner_id, subject_id=subject_id, title=title_for(questions), mode=mode, questions=questions)
    return to_response(repository.add(session, quiz))


def start(session: Session, owner_id: UUID, quiz_id: UUID) -> schemas.AttemptResponse:
    """Open an attempt, or continue the one in progress."""
    quiz = owned.get(session, Quiz, owner_id, quiz_id, "Quiz")
    attempt = repository.open_attempt(session, owner_id, quiz)
    return schemas.AttemptResponse(**to_response(quiz).model_dump(), attempt_id=attempt.id, started_at=attempt.started_at)


def submit_attempt(session: Session, owner_id: UUID, attempt_id: UUID, answers: list[int | None]) -> schemas.QuizResult:
    attempt = owned.get(session, Attempt, owner_id, attempt_id, "Attempt")
    if len(answers) != attempt.total_marks:
        raise ApiError(422, "wrong_answer_count", f"Send {attempt.total_marks} answers.")
    activity.record(session, owner_id, "assessment_completed", "attempt", attempt.id)
    if not repository.submit(session, attempt, answers):
        raise ApiError(409, "already_submitted", "This quiz was already submitted.")
    goals.sync(session, owner_id)
    return result(session, owner_id, attempt_id)


def submit(session: Session, owner_id: UUID, quiz_id: UUID, answers: list[int | None]) -> schemas.QuizResult:
    """Answer a quiz for the first time. Retries go through start() and submit_attempt()."""
    quiz = owned.get(session, Quiz, owner_id, quiz_id, "Quiz")
    if len(answers) != len(quiz.questions):
        raise ApiError(422, "wrong_answer_count", f"Send {len(quiz.questions)} answers.")
    if repository.is_submitted(session, owner_id, quiz_id):
        raise ApiError(409, "already_submitted", "This quiz was already submitted.")
    return submit_attempt(session, owner_id, repository.open_attempt(session, owner_id, quiz).id, answers)


def result(session: Session, owner_id: UUID, attempt_id: UUID) -> schemas.QuizResult:
    attempt = owned.get(session, Attempt, owner_id, attempt_id, "Attempt")
    if attempt.status != "submitted":
        raise ApiError(409, "not_submitted", "Submit this attempt to see its results.")
    names = {str(d.id): d.filename for d in document_repository.search(session, owner_id)[0]}
    marked = [
        schemas.MarkedQuestion(**question, chosen=r.submitted_answer, correct=r.is_correct, filename=names.get(question["document"]))
        for question, r in zip(attempt.quiz.questions, attempt.responses)
    ]
    unanswered = sum(q.chosen is None for q in marked)
    return schemas.QuizResult(
        id=attempt.quiz_id, attempt_id=attempt.id, title=attempt.quiz.title, correct=attempt.score, total=attempt.total_marks,
        unanswered=unanswered, incorrect=attempt.total_marks - attempt.score - unanswered, percent=percent(attempt.score, attempt.total_marks),
        is_retry=attempt.is_retry, duration_seconds=attempt.duration_seconds, submitted_at=attempt.submitted_at, questions=marked,
    )


def list_assessments(session: Session, owner_id: UUID, subject_id: UUID | None, q: str | None, page: int, size: int) -> dict:
    query = select(Quiz).where(Quiz.owner_id == owner_id).order_by(Quiz.created_at.desc(), Quiz.id)
    if subject_id:
        query = query.where(Quiz.subject_id == subject_id)
    if q:
        query = query.where(owned.has_text(q, Quiz.title))
    found = owned.page(session, query, page, size)
    attempts = session.scalars(
        select(Attempt).where(Attempt.owner_id == owner_id, Attempt.quiz_id.in_([quiz.id for quiz in found["items"]])).order_by(Attempt.started_at)
    ).all()

    def summary(quiz: Quiz) -> schemas.AssessmentSummary:
        own = [a for a in attempts if a.quiz_id == quiz.id]
        finished = [a for a in own if a.status == "submitted"]
        return schemas.AssessmentSummary(
            id=quiz.id, title=quiz.title, mode=quiz.mode, subject_id=quiz.subject_id, total_questions=len(quiz.questions), created_at=quiz.created_at,
            attempts=len(finished), best_percent=max((percent(a.score, a.total_marks) for a in finished), default=None),
            last_attempt_id=finished[-1].id if finished else None, in_progress=len(own) > len(finished),
        )

    return {**found, "items": [summary(quiz) for quiz in found["items"]]}


def list_attempts(session: Session, owner_id: UUID, subject_id: UUID | None, status: str | None, page: int, size: int) -> dict:
    query = select(Attempt).join(Quiz).options(joinedload(Attempt.quiz)).where(Attempt.owner_id == owner_id)
    query = query.order_by(func.coalesce(Attempt.submitted_at, Attempt.started_at).desc(), Attempt.id)
    if subject_id:
        query = query.where(Quiz.subject_id == subject_id)
    if status:
        query = query.where(Attempt.status == status)
    found = owned.page(session, query, page, size)
    return {**found, "items": summarise(session, found["items"])}


def summarise(session: Session, attempts: list[Attempt]) -> list[schemas.AttemptSummary]:
    unanswered = dict(session.execute(
        select(Response.attempt_id, func.count()).where(Response.attempt_id.in_([a.id for a in attempts]), Response.submitted_answer.is_(None))
        .group_by(Response.attempt_id)
    ).all())

    def summary(a: Attempt) -> schemas.AttemptSummary:
        done, empty = a.status == "submitted", unanswered.get(a.id, 0)
        return schemas.AttemptSummary(
            id=a.id, quiz_id=a.quiz_id, title=a.quiz.title, subject_id=a.quiz.subject_id, status=a.status, is_retry=a.is_retry, total=a.total_marks,
            correct=a.score, unanswered=empty if done else None, incorrect=a.total_marks - a.score - empty if done else None,
            percent=percent(a.score, a.total_marks) if done else None, duration_seconds=a.duration_seconds,
            started_at=a.started_at, submitted_at=a.submitted_at,
        )

    return [summary(a) for a in attempts]


def progress(session: Session, owner_id: UUID) -> schemas.Progress:
    """First attempts only, because a retry repeats questions whose answers were shown."""
    answers = repository.evidence(session, owner_id)
    names = {a["topic"]: a["title"] for a in answers}
    return schemas.Progress(
        quizzes=[
            schemas.QuizScore(id=a.quiz_id, submitted_at=a.submitted_at, correct=a.score, total=a.total_marks)
            for a in repository.submitted_attempts(session, owner_id, first_only=True)
        ],
        topics=sorted(
            (schemas.TopicProgress(title=names[key], **level) for key, level in topic_results(answers).items()),
            key=lambda t: t.correct / t.answered,
        ),
    )
