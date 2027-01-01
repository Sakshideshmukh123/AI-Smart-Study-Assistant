"""What to do next. Today the suggestions come from fixed rules, and each one shows its evidence.

To add a planning, skill gap or revision agent, write a class with the same `name` and
`suggest` as RuleSource and add it to SOURCES. Saving, repeats and status stay the same.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol
from urllib.parse import quote
from uuid import UUID

from sqlalchemy import case, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core import clock
from backend.app.core.errors import ApiError
from backend.app.models.activity import Recommendation
from backend.app.models.document import Document
from backend.app.models.learning import Subject, Topic
from backend.app.repositories import owned, quizzes
from backend.app.services import activity
from services.mastery import topic_results

REPEAT_AFTER = timedelta(days=7)  # A dismissed or finished suggestion does not come back sooner.
MAX_EXPLORE = 3
OPEN = ("active", "accepted")


@dataclass(frozen=True)
class Suggestion:
    key: str  # The rule and what it is about
    kind: str
    title: str
    reason: str
    evidence: str
    action_label: str
    action_url: str
    priority: str
    subject_id: UUID | None = None


class Source(Protocol):
    name: str

    def suggest(self, session: Session, owner_id: UUID) -> Iterator[Suggestion]: ...


class RuleSource:
    name = "rules"

    def suggest(self, session: Session, owner_id: UUID) -> Iterator[Suggestion]:
        yield from self._topics(session, owner_id)
        yield from self._new_documents(session, owner_id)

    def _topics(self, session, owner_id):
        answers = quizzes.evidence(session, owner_id)
        latest, levels = {a["topic"]: a for a in answers}, topic_results(answers)
        topics = session.scalars(
            select(Topic).join(Subject).where(Topic.owner_id == owner_id, Subject.status == "active").order_by(Topic.subject_id, Topic.position)
        ).all()
        for key, result in levels.items():
            here = next((t for t in topics if t.evidence_key == key), None)
            title, subject_id = latest[key]["title"], latest[key]["subject_id"]
            evidence = f"{result['correct']} of your last {result['answered']} first answers on this topic were right."
            if result["level"] == "weak":
                yield Suggestion(
                    f"weak_topic:{key}", "targeted_revision", f"Revise {title}", "Your quiz answers show that this topic needs work.", evidence,
                    "Practise this topic", f"/student/assessments?topic={quote(key, safe='')}" + (f"&subject={here.subject_id}" if here else ""), "high", subject_id)
            elif result["level"] == "strong":
                following = here and next((
                    t for t in topics if t.subject_id == here.subject_id and t.position > here.position and t.completed_at is None
                    and levels.get(t.evidence_key, {}).get("level") != "strong"), None)
                if following:
                    yield Suggestion(
                        f"next_topic:{following.id}", "next_topic", f"Move on to {following.title}", f"You have shown that you know {title}.", evidence,
                        "Open the subject", f"/student/subjects?subject={here.subject_id}", "medium", here.subject_id)

    def _new_documents(self, session, owner_id):
        query = select(Document.id, Document.filename, Document.subject_id, Document.pages).where(
            Document.owner_id == owner_id, Document.status == "ready", Document.last_opened_at.is_(None)
        ).order_by(Document.created_at.desc()).limit(MAX_EXPLORE)
        for item_id, filename, subject_id, pages in session.execute(query):
            yield Suggestion(
                f"new_document:{item_id}", "explore_document", f"Explore {filename}", "This document is ready, and you have not opened it yet.",
                f"{pages} {'page' if pages == 1 else 'pages'} of text can be used for questions, notes and quizzes.",
                "Ask about it", f"/student/ai-workspace?document={item_id}", "low", subject_id)


SOURCES: list[Source] = [RuleSource()]


def refresh(session: Session, owner_id: UUID) -> None:
    """Save new suggestions, update open ones, and retire active ones that no longer apply."""
    saved = session.scalars(select(Recommendation).where(Recommendation.owner_id == owner_id)).all()
    opened = {r.rule_key: r for r in saved if r.status in OPEN}
    resting = {r.rule_key for r in saved if r.status in ("dismissed", "completed") and clock.now() - r.updated_at < REPEAT_AFTER}
    seen = set()
    for source in SOURCES:
        for s in source.suggest(session, owner_id):
            key = s.key[:260]
            seen.add(key)
            fields = {
                "subject_id": s.subject_id, "recommendation_type": s.kind, "title": s.title[:300], "reason": s.reason, "evidence": s.evidence,
                "action_label": s.action_label, "action_url": s.action_url[:400], "priority": s.priority,
            }
            if key in opened:
                for name, value in fields.items():
                    setattr(opened[key], name, value)
            elif key not in resting:
                session.add(Recommendation(owner_id=owner_id, source=source.name, rule_key=key, **fields))
    for key, item in opened.items():
        if item.status == "active" and key not in seen:
            item.status = "expired"
    try:
        session.commit()
    except IntegrityError:  # The same suggestions were saved by a request at the same moment.
        session.rollback()


def listing(session: Session, owner_id: UUID, statuses: list[str]) -> list[Recommendation]:
    refresh(session, owner_id)
    order = case({"high": 0, "medium": 1, "low": 2}, value=Recommendation.priority)
    query = select(Recommendation).where(Recommendation.owner_id == owner_id, Recommendation.status.in_(statuses))
    return list(session.scalars(query.order_by(order, Recommendation.created_at.desc(), Recommendation.id).limit(50)))


def set_status(session: Session, owner_id: UUID, item_id: UUID, status: str) -> Recommendation:
    item = owned.get(session, Recommendation, owner_id, item_id, "Recommendation")
    if item.status == status:
        return item
    if item.status not in OPEN:
        raise ApiError(409, "closed", "This recommendation is already closed.")
    item.status = status
    if status == "accepted":
        activity.record(session, owner_id, "recommendation_accepted", "recommendation", item.id)
    session.commit()
    return item
