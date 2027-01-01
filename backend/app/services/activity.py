"""The activity timeline, and the names of the items it points to."""

from collections import defaultdict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.activity import Activity, Recommendation
from backend.app.models.document import Document
from backend.app.models.learning import Goal, StudySession, StudyTask, Subject, Topic
from backend.app.models.note import Note
from backend.app.models.placement import PlacementRound
from backend.app.models.quiz import Attempt, Quiz

TITLES = {
    "document": (Document, Document.filename), "note": (Note, Note.title), "goal": (Goal, Goal.title),
    "task": (StudyTask, StudyTask.title), "recommendation": (Recommendation, Recommendation.title), "quiz": (Quiz, Quiz.title),
    "topic": (Topic, Topic.title), "placement": (PlacementRound, PlacementRound.title),
}


def record(session: Session, owner_id: UUID, activity_type: str, resource_type: str, resource_id: UUID) -> None:
    """Add an event. The caller commits, so the event and the change are saved together."""
    session.add(Activity(owner_id=owner_id, activity_type=activity_type, resource_type=resource_type, resource_id=resource_id))


def was_recorded(session: Session, owner_id: UUID, activity_type: str, resource_id: UUID) -> bool:
    query = select(Activity.id).where(
        Activity.owner_id == owner_id, Activity.activity_type == activity_type, Activity.resource_id == resource_id
    )
    return session.scalar(query.limit(1)) is not None


def titles(session: Session, owner_id: UUID, wanted: list[tuple[str, UUID]]) -> dict[tuple[str, UUID], str]:
    """Current names by (type, id). Deleted items are left out."""
    groups = defaultdict(set)
    for kind, item_id in wanted:
        groups[kind].add(item_id)
    found = {}
    for kind, ids in groups.items():
        if kind == "attempt":
            query = select(Attempt.id, Quiz.title).join(Quiz).where(Attempt.id.in_(ids), Attempt.owner_id == owner_id)
        elif kind == "session":
            query = select(StudySession.id, Subject.name).join(Subject, isouter=True).where(StudySession.id.in_(ids), StudySession.owner_id == owner_id)
        elif kind not in TITLES:
            continue  # Lectures are known only to the website.
        else:
            model, title = TITLES[kind]
            query = select(model.id, title).where(model.id.in_(ids), model.owner_id == owner_id)
        found.update({(kind, item_id): title or "Study session" for item_id, title in session.execute(query)})
    return found


def describe(session: Session, owner_id: UUID, rows: list[Activity]) -> list[dict]:
    names = titles(session, owner_id, [(r.resource_type, r.resource_id) for r in rows])
    return [
        {
            "id": r.id, "activity_type": r.activity_type, "resource_type": r.resource_type, "resource_id": r.resource_id,
            "title": names.get((r.resource_type, r.resource_id)), "created_at": r.created_at,
        }
        for r in rows
    ]
