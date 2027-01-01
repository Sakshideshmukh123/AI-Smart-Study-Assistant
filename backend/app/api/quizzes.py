"""Routes for practice quizzes, attempts and progress."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request

from backend.app.api.deps import Db, PageNumber, PageSize, Search, Student, User
from backend.app.core.rate_limit import limit_ai
from backend.app.schemas.common import Page
from backend.app.schemas import quizzes as schemas
from backend.app.services import quizzes as service

router = APIRouter(tags=["quizzes"])


@router.post("/quizzes", status_code=201)
def create_quiz(body: schemas.QuizRequest, request: Request, user: User, session: Db) -> schemas.QuizResponse:
    if body.use_ai:
        limit_ai(request, user.id)
    return service.create(session, user.id, body, request.app.state.settings.gemini_api_key)


@router.post("/quizzes/{quiz_id}/answers")
def submit_quiz(quiz_id: UUID, body: schemas.QuizAnswers, user: User, session: Db) -> schemas.QuizResult:
    return service.submit(session, user.id, quiz_id, body.answers)


@router.get("/assessments")
def list_assessments(
    user: Student, session: Db, subject_id: UUID | None = None, q: Search = None, page: PageNumber = 1, page_size: PageSize = 20
) -> Page[schemas.AssessmentSummary]:
    return service.list_assessments(session, user.id, subject_id, q, page, page_size)


@router.post("/assessments/{quiz_id}/attempts", status_code=201)
def start_attempt(quiz_id: UUID, user: User, session: Db) -> schemas.AttemptResponse:
    """Start or retry an assessment. An attempt that is still open is continued."""
    return service.start(session, user.id, quiz_id)


@router.get("/attempts")
def list_attempts(
    user: Student, session: Db, subject_id: UUID | None = None, status: Literal["in_progress", "submitted"] | None = None,
    page: PageNumber = 1, page_size: PageSize = 20,
) -> Page[schemas.AttemptSummary]:
    return service.list_attempts(session, user.id, subject_id, status, page, page_size)


@router.post("/attempts/{attempt_id}/submit")
def submit_attempt(attempt_id: UUID, body: schemas.QuizAnswers, user: User, session: Db) -> schemas.QuizResult:
    return service.submit_attempt(session, user.id, attempt_id, body.answers)


@router.get("/attempts/{attempt_id}/results")
def read_results(attempt_id: UUID, user: User, session: Db) -> schemas.QuizResult:
    return service.result(session, user.id, attempt_id)


@router.get("/progress")
def read_progress(user: User, session: Db) -> schemas.Progress:
    return service.progress(session, user.id)
