"""Learning goals. Automatic progress is counted from saved records and can never be typed in."""

from datetime import date, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core import clock
from backend.app.core.errors import ApiError
from backend.app.models.learning import Goal, StudySession, StudyTask, Topic
from backend.app.models.quiz import Attempt, Quiz
from backend.app.repositories import owned
from backend.app.schemas import learning as schemas
from backend.app.services import activity, preferences


def status_of(goal: Goal, today: date) -> str:
    if goal.current_value >= goal.target_value:
        return "completed"
    if goal.deadline and goal.deadline < today:
        return "overdue"
    return "in_progress" if goal.current_value else "not_started"


def to_response(goal: Goal, today: date) -> schemas.GoalResponse:
    fields = {name: getattr(goal, name) for name in schemas.GoalResponse.model_fields if name != "status"}
    return schemas.GoalResponse(**fields, status=status_of(goal, today))


def _measure(session: Session, goal: Goal, zone: ZoneInfo) -> int:
    """Count the records between the goal's first and last day, in the student's time zone."""
    value, moment, subject, conditions = {
        "study_minutes": (func.coalesce(func.sum(StudySession.active_seconds), 0), StudySession.started_at, StudySession.subject_id,
                          [StudySession.owner_id == goal.owner_id, StudySession.status == "completed"]),
        "assessments_completed": (func.count(Attempt.id), Attempt.submitted_at, Quiz.subject_id,
                                  [Attempt.owner_id == goal.owner_id, Attempt.status == "submitted", Attempt.quiz_id == Quiz.id]),
        "tasks_completed": (func.count(StudyTask.id), StudyTask.completed_at, StudyTask.subject_id, [StudyTask.owner_id == goal.owner_id]),
        "topics_completed": (func.count(Topic.id), Topic.completed_at, Topic.subject_id, [Topic.owner_id == goal.owner_id]),
    }[goal.metric]
    query = select(value).where(*conditions, moment >= clock.day_start(goal.start_date, zone))
    if goal.deadline:
        query = query.where(moment < clock.day_end(goal.deadline, zone))
    if goal.subject_id:
        query = query.where(subject == goal.subject_id)
    total = session.scalar(query)
    return total // 60 if goal.metric == "study_minutes" else total


def _settle(session: Session, goal: Goal) -> None:
    """Record the moment a goal is reached. Reaching it again later is not a new event."""
    reached = goal.current_value >= goal.target_value
    if reached and goal.completed_at is None:
        goal.completed_at = clock.now()
        if not activity.was_recorded(session, goal.owner_id, "goal_completed", goal.id):
            activity.record(session, goal.owner_id, "goal_completed", "goal", goal.id)
    elif not reached:
        goal.completed_at = None


def sync(session: Session, owner_id: UUID) -> None:
    """Recount automatic goals. Call it after anything that can count as progress."""
    zone = preferences.zone_of(session, owner_id)
    for goal in session.scalars(select(Goal).where(Goal.owner_id == owner_id, Goal.metric != "manual")):
        goal.current_value = _measure(session, goal, zone)
        _settle(session, goal)
    session.commit()


def _check_dates(goal: Goal) -> None:
    if goal.deadline and goal.deadline < goal.start_date:
        raise ApiError(422, "invalid_dates", "The deadline must not be before the start date.")


def create(session: Session, owner_id: UUID, request: schemas.GoalRequest) -> schemas.GoalResponse:
    owned.check_subject(session, owner_id, request.subject_id)
    today = preferences.today(session, owner_id)
    goal = Goal(owner_id=owner_id, current_value=0, **request.model_dump())
    goal.start_date = request.start_date or today
    if goal.deadline is None and request.goal_type in ("daily", "weekly"):
        goal.deadline = goal.start_date + timedelta(days=6 if request.goal_type == "weekly" else 0)
    _check_dates(goal)
    session.add(goal)
    session.flush()
    activity.record(session, owner_id, "goal_created", "goal", goal.id)
    sync(session, owner_id)
    return to_response(goal, today)


def change(session: Session, owner_id: UUID, goal_id: UUID, patch: schemas.GoalPatch) -> schemas.GoalResponse:
    goal, changes = owned.get(session, Goal, owner_id, goal_id, "Goal"), patch.changes()
    if "current_value" in changes and goal.metric != "manual":
        raise ApiError(422, "automatic_goal", "This goal is counted from your recorded work, so its progress cannot be typed in.")
    owned.check_subject(session, owner_id, changes.get("subject_id"))
    for name, value in changes.items():
        setattr(goal, name, value)
    _check_dates(goal)
    _settle(session, goal)
    sync(session, owner_id)
    return to_response(goal, preferences.today(session, owner_id))


def listing(session: Session, owner_id: UUID, status: str | None = None, subject_id: UUID | None = None, goal_type: str | None = None) -> list[schemas.GoalResponse]:
    today = preferences.today(session, owner_id)
    query = select(Goal).where(Goal.owner_id == owner_id).order_by(Goal.deadline.is_(None), Goal.deadline, Goal.created_at)
    if subject_id:
        query = query.where(Goal.subject_id == subject_id)
    if goal_type:
        query = query.where(Goal.goal_type == goal_type)
    found = [to_response(goal, today) for goal in session.scalars(query)]
    return [goal for goal in found if status in (None, goal.status)]
