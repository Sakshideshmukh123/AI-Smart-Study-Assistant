"""Connects the existing study tools to a user's saved documents."""

import base64
import logging
from contextlib import contextmanager
from datetime import date, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.core.errors import ApiError
from backend.app.repositories import documents as repository
from backend.app.schemas import study as schemas
from backend.app.schemas.documents import DocumentCategory
from services.agent_service import TOOL_LABELS, run_exam_agent, summarize_result
from services.answer_writer import build_context, write_answer
from services.blueprint import build_local_blueprint, write_blueprint
from services.gemini_service import GeminiError, GeminiService
from services.pyq_engine import run_pyq_analysis
from services.report_generator import generate_answer_pdf, generate_plan_pdf
from services.study_planner import write_study_plan
from services.syllabus import extract_syllabus_topics
from services.visualizer import generate_schedule_image

logger = logging.getLogger(__name__)
LIBRARY_NAMES = {
    DocumentCategory.SYLLABUS: "Syllabus", DocumentCategory.PYQ: "PYQ Papers", DocumentCategory.NOTES: "Faculty Notes",
}


def load_library(session: Session, owner_id: UUID) -> dict:
    """The user's documents in the shape the shared services expect."""
    library = {name: {} for name in LIBRARY_NAMES.values()}
    for document in reversed(repository.list_for_owner(session, owner_id)):
        shelf = library[LIBRARY_NAMES[DocumentCategory(document.category)]]
        name, copy = document.filename, 2
        while name in shelf:
            name, copy = f"{document.filename} ({copy})", copy + 1
        shelf[name] = {"text": document.text, "pages": document.pages}
    return library


def _gemini(api_key: str) -> GeminiService:
    gemini = GeminiService(api_key)
    if not gemini.is_connected:
        raise ApiError(503, "ai_not_configured", "This needs Gemini. Set GEMINI_API_KEY for the API and restart it.")
    return gemini


@contextmanager
def _reporting_ai_errors():
    try:
        yield
    except GeminiError as exc:
        logger.warning("Gemini request failed: %s", exc)
        raise ApiError(502, "ai_failed", str(exc)[:300]) from exc


def _download(filename: str, media_type: str, content: bytes | None) -> list[schemas.Download]:
    if not content:
        return []
    return [schemas.Download(filename=filename, media_type=media_type, data=base64.b64encode(content).decode())]


def answer(session: Session, owner_id: UUID, request: schemas.AnswerRequest, api_key: str) -> schemas.AnswerResponse:
    gemini = _gemini(api_key)
    library = load_library(session, owner_id) if request.use_documents else {}
    with _reporting_ai_errors():
        text = write_answer(gemini, request.question, f"{request.marks} Marks", request.subject, build_context(library))
    return schemas.AnswerResponse(
        text=text,
        sources=[schemas.Source(filename=name) for shelf in library.values() for name in shelf],
        downloads=_download(
            "answer.pdf", "application/pdf", generate_answer_pdf(request.question, text, str(request.marks), request.subject)
        ),
    )


def run_agent(session: Session, owner_id: UUID, goal: str, api_key: str) -> schemas.AgentResponse:
    result = run_exam_agent(goal, api_key, load_library(session, owner_id))
    if result.get("error"):
        logger.warning("Agent run failed: %s", result["error"])
        raise ApiError(502, "ai_failed", result["error"][:300])

    sources = {}
    for step in result["trace"]:
        for match in step["result"].get("matches", []):
            sources[(match["source"], match["text"])] = schemas.Source(filename=match["source"], excerpt=match["text"])
    updates = result["state_updates"]
    plan, model_answer = updates.get("study_plan", {}), updates.get("generated_answer", {})
    return schemas.AgentResponse(
        mode=result["mode"],
        text=result["final_text"],
        steps=[
            schemas.AgentStep(
                tool=step["tool"],
                label=TOOL_LABELS.get(step["tool"], step["tool"]),
                summary=summarize_result(step["tool"], step["result"]),
                ok="error" not in step["result"],
            )
            for step in result["trace"]
        ],
        sources=list(sources.values()),
        downloads=_download("answer.pdf", "application/pdf", model_answer.get("pdf_bytes"))
        + _download("study-plan.pdf", "application/pdf", plan.get("pdf_bytes"))
        + _download("timetable.png", "image/png", plan.get("img_bytes")),
    )


def study_plan(session: Session, owner_id: UUID, request: schemas.PlanRequest, api_key: str) -> schemas.PlanResponse:
    gemini = _gemini(api_key)
    questions = [r["question"] for r in run_pyq_analysis(load_library(session, owner_id)["PYQ Papers"])[:5]]
    days_left = (request.exam_date - date.today()).days
    with _reporting_ai_errors():
        plan = write_study_plan(gemini, request.exam_date, days_left, request.daily_hours, request.subjects, questions)
    exam_day = datetime.combine(request.exam_date, datetime.min.time())
    try:
        image = generate_schedule_image(plan["schedule"], exam_day.strftime("%d %B %Y"))
    except Exception:  # The schedule is written by the model, so its shape is not guaranteed.
        logger.warning("The timetable image could not be drawn", exc_info=True)
        image = None
    return schemas.PlanResponse(
        text=plan["text"],
        downloads=_download("study-plan.pdf", "application/pdf", generate_plan_pdf(plan["text"], request.subjects, exam_day, days_left))
        + _download("timetable.png", "image/png", image),
    )


def blueprint(session: Session, owner_id: UUID, request: schemas.BlueprintRequest, api_key: str) -> schemas.BlueprintResponse:
    library = load_library(session, owner_id)
    topics = extract_syllabus_topics(library["Syllabus"])
    details = (request.subject, request.total_marks, request.duration, topics, run_pyq_analysis(library["PYQ Papers"]))
    if request.use_ai:
        gemini = _gemini(api_key)
        with _reporting_ai_errors():
            text = write_blueprint(gemini, *details)
    else:
        text = build_local_blueprint(*details)
    return schemas.BlueprintResponse(
        mode="gemini" if request.use_ai else "template",
        text=text,
        topics=topics,
        downloads=_download(
            "question-paper-blueprint.pdf", "application/pdf",
            generate_plan_pdf(text, [request.subject], title="Question Paper Blueprint"),
        ),
    )
