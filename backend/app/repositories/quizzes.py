"""Quiz queries. Every function needs the owner, so one user can never reach another's quizzes."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.app.models.quiz import Quiz


def add(session: Session, quiz: Quiz) -> Quiz:
    session.add(quiz)
    session.commit()
    return quiz


def get_for_owner(session: Session, owner_id: UUID, quiz_id: UUID) -> Quiz | None:
    return session.scalar(select(Quiz).where(Quiz.id == quiz_id, Quiz.owner_id == owner_id))


def submitted_for_owner(session: Session, owner_id: UUID) -> list[Quiz]:
    """Finished quizzes, oldest first."""
    query = select(Quiz).where(Quiz.owner_id == owner_id, Quiz.submitted_at.is_not(None)).order_by(Quiz.submitted_at)
    return list(session.scalars(query))


def submit(session: Session, owner_id: UUID, quiz_id: UUID, answers: list[int | None]) -> bool:
    """Save the answers once. False when the quiz was already submitted, even by a request at the same moment."""
    result = session.execute(
        update(Quiz)
        .where(Quiz.id == quiz_id, Quiz.owner_id == owner_id, Quiz.submitted_at.is_(None))
        .values(answers=answers, submitted_at=datetime.now(timezone.utc))
    )
    session.commit()
    return result.rowcount == 1


def answers_for_owner(session: Session, owner_id: UUID) -> list[dict]:
    """Every marked answer, oldest first, in the shape services.mastery expects."""
    return [
        {"topic": question["topic"], "correct": answer == question["answer"]}
        for quiz in submitted_for_owner(session, owner_id)
        for question, answer in zip(quiz.questions, quiz.answers)
    ]
