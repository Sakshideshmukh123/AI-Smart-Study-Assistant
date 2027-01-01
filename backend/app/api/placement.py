"""Routes for placement preparation, lectures and rewards. Students only."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Path, Request, UploadFile

from backend.app.api.deps import Db, Student
from backend.app.core.rate_limit import limit_ai
from backend.app.schemas import placement as schemas
from backend.app.services import placement, rewards

router = APIRouter()
VideoId = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{11}$")]


@router.get("/student/rewards", tags=["rewards"])
def read_rewards(user: Student, session: Db) -> schemas.Rewards:
    return rewards.summary(session, user.id)


@router.get("/videos/watched", tags=["lectures"])
def list_watched(user: Student, session: Db) -> list[str]:
    return placement.watched(session, user.id)


@router.put("/videos/{video_id}/watched", status_code=204, tags=["lectures"])
def mark_watched(video_id: VideoId, user: Student, session: Db) -> None:
    placement.set_watched(session, user.id, video_id, True)


@router.delete("/videos/{video_id}/watched", status_code=204, tags=["lectures"])
def unmark_watched(video_id: VideoId, user: Student, session: Db) -> None:
    placement.set_watched(session, user.id, video_id, False)


@router.get("/placement", tags=["placement"])
def read_overview(user: Student, session: Db) -> schemas.Overview:
    """Results of every round type, the weakest areas and what to practise."""
    return placement.overview(session, user.id)


@router.put("/placement/resume", tags=["placement"])
def save_resume(request: Request, user: Student, session: Db, file: Annotated[UploadFile, File()]) -> schemas.ResumeInfo:
    """Read a PDF, DOCX or TXT resume. Only its text is kept. Interview rounds send it to Gemini."""
    settings = request.app.state.settings
    return placement.save_resume(session, user.id, file.filename or "resume", file.file.read(), settings.max_pdf_pages)


@router.delete("/placement/resume", status_code=204, tags=["placement"])
def delete_resume(user: Student, session: Db) -> None:
    placement.remove_resume(session, user.id)


@router.post("/placement/rounds", status_code=201, tags=["placement"])
def start_round(body: schemas.RoundRequest, request: Request, user: Student, session: Db) -> schemas.RoundDetail:
    if body.kind not in placement.TIME_LIMITS:
        limit_ai(request, user.id)
    return placement.start(session, user.id, body, request.app.state.settings.gemini_api_key)


@router.get("/placement/rounds/{round_id}", tags=["placement"])
def read_round(round_id: UUID, user: Student, session: Db) -> schemas.RoundDetail:
    return placement.read(session, user.id, round_id)


@router.post("/placement/rounds/{round_id}/answer", tags=["placement"])
def answer_round(round_id: UUID, body: schemas.Reply, request: Request, user: Student, session: Db) -> schemas.RoundDetail:
    limit_ai(request, user.id)
    return placement.answer(session, user.id, round_id, body.text, request.app.state.settings.gemini_api_key)


@router.post("/placement/rounds/{round_id}/finish", tags=["placement"])
def finish_round(round_id: UUID, request: Request, user: Student, session: Db) -> schemas.RoundDetail:
    """Score an interview or a discussion with Gemini."""
    limit_ai(request, user.id)
    return placement.finish(session, user.id, round_id, request.app.state.settings.gemini_api_key)


@router.post("/placement/rounds/{round_id}/submit", tags=["placement"])
def submit_test(round_id: UUID, body: schemas.Answers, user: Student, session: Db) -> schemas.RoundDetail:
    return placement.submit(session, user.id, round_id, body.answers)


@router.delete("/placement/rounds/{round_id}", status_code=204, tags=["placement"])
def delete_round(round_id: UUID, user: Student, session: Db) -> None:
    placement.remove(session, user.id, round_id)
