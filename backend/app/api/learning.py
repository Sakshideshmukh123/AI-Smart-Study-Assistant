"""Routes for subjects, topics, goals, study tasks, study sessions and preferences. Students only."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import AwareDatetime

from backend.app.api.deps import Db, PageNumber, PageSize, Student
from backend.app.models.learning import Goal, StudyTask
from backend.app.repositories import owned
from backend.app.schemas import learning as schemas
from backend.app.schemas.common import Page
from backend.app.services import goals, planning, preferences, subjects

router = APIRouter()


@router.get("/student/preferences", tags=["student"])
def read_preferences(user: Student, session: Db) -> schemas.Preferences:
    return preferences.read(session, user.id)


@router.patch("/student/preferences", tags=["student"])
def change_preferences(body: schemas.PreferencesPatch, user: Student, session: Db) -> schemas.Preferences:
    return preferences.save(session, user.id, body)


# --- Subjects and topics ---

@router.get("/subjects", tags=["subjects"])
def list_subjects(user: Student, session: Db, status: Literal["active", "archived"] | None = None) -> list[schemas.SubjectSummary]:
    return subjects.listing(session, user.id, status)


@router.post("/subjects", status_code=201, tags=["subjects"])
def create_subject(body: schemas.SubjectRequest, user: Student, session: Db) -> schemas.SubjectSummary:
    return subjects.create(session, user.id, body)


@router.get("/subjects/{subject_id}", tags=["subjects"])
def read_subject(subject_id: UUID, user: Student, session: Db) -> schemas.SubjectDetail:
    return subjects.detail(session, user.id, subject_id)


@router.patch("/subjects/{subject_id}", tags=["subjects"])
def change_subject(subject_id: UUID, body: schemas.SubjectPatch, user: Student, session: Db) -> schemas.SubjectSummary:
    return subjects.change(session, user.id, subject_id, body)


@router.delete("/subjects/{subject_id}", status_code=204, tags=["subjects"])
def delete_subject(subject_id: UUID, user: Student, session: Db) -> None:
    subjects.remove(session, user.id, subject_id)


@router.post("/subjects/{subject_id}/topics", status_code=201, tags=["subjects"])
def add_topic(subject_id: UUID, body: schemas.TopicRequest, user: Student, session: Db) -> schemas.TopicResponse:
    return subjects.add_topic(session, user.id, subject_id, body)


@router.post("/subjects/{subject_id}/topics/import", tags=["subjects"])
def import_topics(subject_id: UUID, body: schemas.TopicImport, user: Student, session: Db) -> dict[str, int]:
    """Add the topics found in a syllabus. Topics that are already there are skipped."""
    return {"added": subjects.import_topics(session, user.id, subject_id, body.document_id)}


@router.patch("/topics/{topic_id}", tags=["subjects"])
def change_topic(topic_id: UUID, body: schemas.TopicPatch, user: Student, session: Db) -> schemas.TopicResponse:
    return subjects.change_topic(session, user.id, topic_id, body)


@router.delete("/topics/{topic_id}", status_code=204, tags=["subjects"])
def delete_topic(topic_id: UUID, user: Student, session: Db) -> None:
    subjects.remove_topic(session, user.id, topic_id)


# --- Goals ---

@router.get("/goals", tags=["goals"])
def list_goals(
    user: Student, session: Db, status: schemas.GoalStatus | None = None, subject_id: UUID | None = None, goal_type: schemas.GoalType | None = None,
    page: PageNumber = 1, page_size: PageSize = 50,
) -> Page[schemas.GoalResponse]:
    found = goals.listing(session, user.id, status, subject_id, goal_type)
    return {"items": found[(page - 1) * page_size : page * page_size], "total": len(found), "page": page, "page_size": page_size}


@router.post("/goals", status_code=201, tags=["goals"])
def create_goal(body: schemas.GoalRequest, user: Student, session: Db) -> schemas.GoalResponse:
    return goals.create(session, user.id, body)


@router.patch("/goals/{goal_id}", tags=["goals"])
def change_goal(goal_id: UUID, body: schemas.GoalPatch, user: Student, session: Db) -> schemas.GoalResponse:
    return goals.change(session, user.id, goal_id, body)


@router.delete("/goals/{goal_id}", status_code=204, tags=["goals"])
def delete_goal(goal_id: UUID, user: Student, session: Db) -> None:
    session.delete(owned.get(session, Goal, user.id, goal_id, "Goal"))
    session.commit()


# --- Study tasks ---

@router.get("/study-tasks", tags=["study planner"])
def list_tasks(
    user: Student, session: Db,
    start: Annotated[AwareDatetime | None, Query(description="Planned at or after this moment")] = None,
    end: Annotated[AwareDatetime | None, Query(description="Planned before this moment")] = None,
    subject_id: UUID | None = None, status: Literal["open", "late", "completed"] | None = None, page: PageNumber = 1, page_size: PageSize = 100,
) -> Page[schemas.TaskResponse]:
    return planning.list_tasks(session, user.id, start, end, subject_id, status, page, page_size)


@router.post("/study-tasks", status_code=201, tags=["study planner"])
def create_task(body: schemas.TaskRequest, user: Student, session: Db) -> schemas.TaskResponse:
    return planning.create_task(session, user.id, body)


@router.patch("/study-tasks/{task_id}", tags=["study planner"])
def change_task(task_id: UUID, body: schemas.TaskPatch, user: Student, session: Db) -> schemas.TaskResponse:
    return planning.change_task(session, user.id, task_id, body)


@router.delete("/study-tasks/{task_id}", status_code=204, tags=["study planner"])
def delete_task(task_id: UUID, user: Student, session: Db) -> None:
    session.delete(owned.get(session, StudyTask, user.id, task_id, "Task"))
    session.commit()


# --- Study sessions ---

@router.post("/study-sessions", status_code=201, tags=["focus"])
def start_session(body: schemas.SessionRequest, user: Student, session: Db) -> schemas.SessionResponse:
    return planning.to_response(planning.start_session(session, user.id, body))


@router.get("/study-sessions", tags=["focus"])
def list_sessions(user: Student, session: Db, subject_id: UUID | None = None, page: PageNumber = 1, page_size: PageSize = 10) -> Page[schemas.SessionResponse]:
    """Finished sessions, newest first."""
    return planning.list_sessions(session, user.id, subject_id, page, page_size)


@router.get("/study-sessions/open", tags=["focus"])
def read_open_session(user: Student, session: Db) -> schemas.SessionResponse | None:
    """The session that is running or paused, so the timer can continue after a refresh."""
    item = planning.open_session(session, user.id)
    return planning.to_response(item) if item else None


@router.patch("/study-sessions/{session_id}", tags=["focus"])
def change_session(session_id: UUID, body: schemas.SessionPatch, user: Student, session: Db) -> schemas.SessionResponse | None:
    item = planning.change_session(session, user.id, session_id, body.action)
    return planning.to_response(item) if item else None
