"""Live multi-agent runs."""

import json
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.agents.coach import CoachTools, run_coach
from backend.app.api.deps import User
from backend.app.core.rate_limit import limit_ai
from backend.app.models.quiz import Quiz
from backend.app.repositories import quizzes as quiz_repository
from backend.app.schemas.documents import DocumentCategory
from backend.app.services.documents import load_topic_map
from backend.app.services.quizzes import title_for, to_response
from services.gemini_service import GeminiService

router = APIRouter(tags=["exam coach"])


class CoachRequest(BaseModel):
    days: int = Field(7, ge=1, le=60)
    hours: int = Field(2, ge=1, le=10, description="Study hours per day")


def _tools(engine, owner_id: UUID, api_key: str) -> CoachTools:
    # Each tool opens its own short session, because the run outlives the request's session.
    def load_topics():
        with Session(engine) as session:
            found = load_topic_map(session, owner_id)
            return found.topics, found.counts[DocumentCategory.PYQ]

    def save_quiz(questions):
        with Session(engine) as session:
            quiz = quiz_repository.add(session, Quiz(owner_id=owner_id, title=title_for(questions), mode="notes", questions=questions))
            return to_response(quiz).model_dump(mode="json")

    gemini = GeminiService(api_key)
    return CoachTools(load_topics=load_topics, save_quiz=save_quiz, gemini=gemini if gemini.is_connected else None)


@router.post("/coach/runs", response_class=StreamingResponse, responses={200: {"content": {"application/x-ndjson": {}}}})
def run(body: CoachRequest, request: Request, user: User):
    """Run the agent team. The reply is one JSON event per line, sent while the agents work."""
    limit_ai(request, user.id)
    tools = _tools(request.app.state.engine, user.id, request.app.state.settings.gemini_api_key)
    lines = (json.dumps(event) + "\n" for event in run_coach(tools, body.days, body.hours))
    return StreamingResponse(lines, media_type="application/x-ndjson", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
