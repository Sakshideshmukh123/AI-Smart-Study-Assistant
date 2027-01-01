"""Routes for answers, agent runs, study plans and question paper blueprints."""

from fastapi import APIRouter, Request

from backend.app.api.deps import Db, User
from backend.app.core.rate_limit import limit_ai
from backend.app.schemas import study as schemas
from backend.app.services import study as service

router = APIRouter(tags=["study tools"])


@router.post("/answers")
def create_answer(body: schemas.AnswerRequest, request: Request, user: User, session: Db) -> schemas.AnswerResponse:
    limit_ai(request, user.id)
    return service.answer(session, user.id, body, request.app.state.settings.gemini_api_key)


@router.post("/agent/runs")
def run_agent(body: schemas.AgentRequest, request: Request, user: User, session: Db) -> schemas.AgentResponse:
    limit_ai(request, user.id)
    return service.run_agent(session, user.id, body.goal, request.app.state.settings.gemini_api_key)


@router.post("/study-plans")
def create_study_plan(body: schemas.PlanRequest, request: Request, user: User, session: Db) -> schemas.PlanResponse:
    limit_ai(request, user.id)
    return service.study_plan(session, user.id, body, request.app.state.settings.gemini_api_key)


@router.post("/blueprints")
def create_blueprint(body: schemas.BlueprintRequest, request: Request, user: User, session: Db) -> schemas.BlueprintResponse:
    if body.use_ai:
        limit_ai(request, user.id)
    return service.blueprint(session, user.id, body, request.app.state.settings.gemini_api_key)
