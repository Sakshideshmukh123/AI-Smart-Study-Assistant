"""Routes for practice quizzes and progress."""

from uuid import UUID

from fastapi import APIRouter, Request

from backend.app.api.documents import Db, User
from backend.app.schemas import quizzes as schemas
from backend.app.services import quizzes as service

router = APIRouter(tags=["quizzes"])


@router.post("/quizzes", status_code=201)
def create_quiz(body: schemas.QuizRequest, request: Request, user: User, session: Db) -> schemas.QuizResponse:
    return service.create(session, user.id, body, request.app.state.settings.gemini_api_key)


@router.post("/quizzes/{quiz_id}/answers")
def submit_quiz(quiz_id: UUID, body: schemas.QuizAnswers, user: User, session: Db) -> schemas.QuizResult:
    return service.submit(session, user.id, quiz_id, body.answers)


@router.get("/progress")
def read_progress(user: User, session: Db) -> schemas.Progress:
    return service.progress(session, user.id)
