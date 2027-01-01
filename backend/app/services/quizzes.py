"""Creates, marks and summarises practice quizzes."""

import logging
import secrets
from datetime import timezone
from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.core.errors import ApiError
from backend.app.models.quiz import Quiz
from backend.app.repositories import documents as document_repository
from backend.app.repositories import quizzes as repository
from backend.app.schemas import quizzes as schemas
from backend.app.services.ai import connect_gemini, reporting_ai_errors
from backend.app.services.documents import load_topic_map
from services.mastery import topic_results
from services.quiz_builder import build_quiz, write_quiz

logger = logging.getLogger(__name__)


def to_response(quiz: Quiz) -> schemas.QuizResponse:
    return schemas.QuizResponse(id=quiz.id, mode=quiz.mode, questions=quiz.questions)


def create(session: Session, owner_id: UUID, request: schemas.QuizRequest, api_key: str) -> schemas.QuizResponse:
    topics = load_topic_map(session, owner_id).topics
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
    return to_response(repository.add(session, Quiz(owner_id=owner_id, mode=mode, questions=questions)))


def submit(session: Session, owner_id: UUID, quiz_id: UUID, answers: list[int | None]) -> schemas.QuizResult:
    quiz = repository.get_for_owner(session, owner_id, quiz_id)
    if quiz is None:
        raise ApiError(404, "not_found", "Quiz not found.")
    if len(answers) != len(quiz.questions):
        raise ApiError(422, "wrong_answer_count", f"Send {len(quiz.questions)} answers.")
    if not repository.submit(session, owner_id, quiz_id, answers):
        raise ApiError(409, "already_submitted", "This quiz was already submitted.")

    names = {str(d.id): d.filename for d in document_repository.list_for_owner(session, owner_id)}
    marked = [
        schemas.MarkedQuestion(**question, chosen=chosen, correct=chosen == question["answer"], filename=names.get(question["document"]))
        for question, chosen in zip(quiz.questions, answers)
    ]
    return schemas.QuizResult(id=quiz.id, correct=sum(q.correct for q in marked), total=len(marked), questions=marked)


def progress(session: Session, owner_id: UUID) -> schemas.Progress:
    quizzes = repository.submitted_for_owner(session, owner_id)
    titles = {q["topic"]: q["topic_title"] for quiz in quizzes for q in quiz.questions}
    levels = topic_results(repository.answers_for_owner(session, owner_id))
    return schemas.Progress(
        quizzes=[
            schemas.QuizScore(
                id=quiz.id,
                # SQLite does not store the time zone. The app always saves UTC.
                submitted_at=quiz.submitted_at if quiz.submitted_at.tzinfo else quiz.submitted_at.replace(tzinfo=timezone.utc),
                correct=sum(a == q["answer"] for q, a in zip(quiz.questions, quiz.answers)),
                total=len(quiz.questions),
            )
            for quiz in quizzes
        ],
        topics=sorted(
            (schemas.TopicProgress(title=titles[key], **level) for key, level in levels.items()),
            key=lambda t: t.correct / t.answered,
        ),
    )
