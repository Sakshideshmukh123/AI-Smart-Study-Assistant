"""Study tasks and focus sessions."""

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core import clock
from backend.app.core.errors import ApiError
from backend.app.models.learning import StudySession, StudyTask
from backend.app.repositories import owned
from backend.app.schemas import learning as schemas
from backend.app.services import activity, goals

SHORTEST_SESSION = 60  # seconds
OPEN = ("running", "paused")


# --- Tasks ---

def list_tasks(
    session: Session, owner_id: UUID, start: datetime | None, end: datetime | None, subject_id: UUID | None, status: str | None, page: int, size: int
) -> dict:
    query = select(StudyTask).where(StudyTask.owner_id == owner_id).order_by(StudyTask.scheduled_at, StudyTask.id)
    if start:
        query = query.where(StudyTask.scheduled_at >= start)
    if end:
        query = query.where(StudyTask.scheduled_at < end)
    if subject_id:
        query = query.where(StudyTask.subject_id == subject_id)
    if status == "completed":
        query = query.where(StudyTask.completed_at.is_not(None))
    elif status:
        query = query.where(StudyTask.completed_at.is_(None))
        if status == "late":
            query = query.where(StudyTask.scheduled_at < clock.now())
    return owned.page(session, query, page, size)


def _check_deadline(task: StudyTask) -> None:
    if task.deadline and task.deadline < task.scheduled_at:
        raise ApiError(422, "invalid_dates", "The deadline must not be before the planned time.")


def create_task(session: Session, owner_id: UUID, request: schemas.TaskRequest) -> StudyTask:
    owned.check_subject(session, owner_id, request.subject_id)
    task = StudyTask(owner_id=owner_id, **request.model_dump())
    _check_deadline(task)
    session.add(task)
    session.commit()
    return task


def change_task(session: Session, owner_id: UUID, task_id: UUID, patch: schemas.TaskPatch) -> StudyTask:
    task, changes = owned.get(session, StudyTask, owner_id, task_id, "Task"), patch.changes()
    owned.check_subject(session, owner_id, changes.get("subject_id"))
    completed = changes.pop("is_completed", None)
    for name, value in changes.items():
        setattr(task, name, value)
    _check_deadline(task)
    if completed and task.completed_at is None:
        task.completed_at = clock.now()
        if not activity.was_recorded(session, owner_id, "task_completed", task.id):
            activity.record(session, owner_id, "task_completed", "task", task.id)
    elif completed is False:
        task.completed_at = None
    session.commit()
    goals.sync(session, owner_id)
    return task


# --- Focus sessions. The server keeps the time, so a refresh, a closed tab or a changed clock cannot alter it. ---

def _studied(item: StudySession) -> int:
    """Seconds studied so far. Never more than planned, so a forgotten timer does not count as study."""
    running = (clock.now() - item.resumed_at).total_seconds() if item.resumed_at else 0
    return min(item.planned_minutes * 60, item.active_seconds + max(0, int(running)))


def to_response(item: StudySession) -> schemas.SessionResponse:
    fields = {name: getattr(item, name) for name in schemas.SessionResponse.model_fields if name != "active_seconds"}
    return schemas.SessionResponse(**fields, active_seconds=_studied(item))


def open_session(session: Session, owner_id: UUID) -> StudySession | None:
    return session.scalar(select(StudySession).where(StudySession.owner_id == owner_id, StudySession.status.in_(OPEN)))


def start_session(session: Session, owner_id: UUID, request: schemas.SessionRequest) -> StudySession:
    owned.check_subject(session, owner_id, request.subject_id)
    now = clock.now()
    item = StudySession(owner_id=owner_id, started_at=now, resumed_at=now, **request.model_dump())
    session.add(item)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ApiError(409, "session_open", "Finish or discard your current session first.") from exc
    return item


def change_session(session: Session, owner_id: UUID, session_id: UUID, action: str) -> StudySession | None:
    """Returns None when the session was discarded."""
    item = owned.get(session, StudySession, owner_id, session_id, "Session")
    if item.status == "completed":
        raise ApiError(409, "session_finished", "This session is already finished.")
    studied = _studied(item)
    if action == "discard":
        session.delete(item)
        session.commit()
        return None
    if action == "pause" and item.status == "running":
        item.status, item.active_seconds, item.resumed_at = "paused", studied, None
    elif action == "resume" and item.status == "paused":
        item.status, item.resumed_at = "running", clock.now()
    elif action == "complete":
        if studied < SHORTEST_SESSION:
            raise ApiError(422, "too_short", "Study for at least one minute, or discard the session.")
        # If the timer ran out while the page was closed, the session ended at that moment and not now.
        end = item.resumed_at + timedelta(seconds=studied - item.active_seconds) if item.resumed_at else clock.now()
        item.status, item.active_seconds, item.resumed_at, item.ended_at = "completed", studied, None, end
        activity.record(session, owner_id, "session_completed", "session", item.id)
    session.commit()
    if action == "complete":
        goals.sync(session, owner_id)
    return item


def list_sessions(session: Session, owner_id: UUID, subject_id: UUID | None, page: int, size: int) -> dict:
    query = select(StudySession).where(StudySession.owner_id == owner_id, StudySession.status == "completed").order_by(StudySession.started_at.desc())
    if subject_id:
        query = query.where(StudySession.subject_id == subject_id)
    found = owned.page(session, query, page, size)
    return {**found, "items": [to_response(item) for item in found["items"]]}
