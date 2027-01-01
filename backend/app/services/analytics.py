"""Statistics for the dashboard and the analytics page. Everything is counted from saved records."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core import clock
from backend.app.core.security import CurrentUser
from backend.app.models.activity import Activity
from backend.app.models.document import Document
from backend.app.models.learning import StudySession, StudyTask
from backend.app.models.note import Note
from backend.app.models.quiz import Attempt
from backend.app.repositories import documents as document_repository
from backend.app.repositories import quizzes
from backend.app.schemas import workspace as schemas
from backend.app.services import activity, goals, preferences, recommendations, subjects
from backend.app.services.quizzes import percent, summarise

HEATMAP_DAYS = 26 * 7
COMPARE = 3  # First attempts on each side of the improvement figure


def _seconds_by_day(session: Session, owner_id: UUID, zone: ZoneInfo) -> dict[date, int]:
    """A session counts for the day it started on."""
    query = select(StudySession.started_at, StudySession.active_seconds).where(StudySession.owner_id == owner_id, StudySession.status == "completed")
    days = defaultdict(int)
    for started, seconds in session.execute(query):
        days[clock.local_day(started, zone)] += seconds
    return days


def _streak(active: set[date], today: date) -> int:
    """Days in a row with study, up to today. Today can still be open, so a streak that ended yesterday is alive."""
    day = today if today in active else today - timedelta(days=1)
    length = 0
    while day in active:
        length, day = length + 1, day - timedelta(days=1)
    return length


def _days(seconds: dict[date, int], tests: Counter, first: date, last: date, all_days: bool = False) -> list[schemas.Day]:
    wanted = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    return [schemas.Day(date=d, minutes=round(seconds.get(d, 0) / 60), assessments=tests[d]) for d in wanted if all_days or d in seconds or tests[d]]


def _mean(attempts: list[Attempt]) -> int:
    return round(sum(100 * a.score / a.total_marks for a in attempts) / len(attempts))


def dashboard(session: Session, user: CurrentUser) -> schemas.Dashboard:
    owner_id, zone, now = user.id, preferences.zone_of(session, user.id), clock.now()
    today = clock.local_day(now, zone)
    count = lambda model, *conditions: session.scalar(select(func.count()).select_from(model).where(model.owner_id == owner_id, *conditions))  # noqa: E731

    seconds, attempts = _seconds_by_day(session, owner_id, zone), quizzes.submitted_attempts(session, owner_id)
    tests = Counter(clock.local_day(a.submitted_at, zone) for a in attempts)
    first = [a for a in attempts if not a.is_retry]
    all_goals, all_subjects = goals.listing(session, owner_id), subjects.listing(session, owner_id, "active")
    documents, total_documents = document_repository.search(session, owner_id, sort="recent", limit=5)
    pending = select(StudyTask).where(StudyTask.owner_id == owner_id, StudyTask.completed_at.is_(None))
    recent = session.scalars(select(Activity).where(Activity.owner_id == owner_id).order_by(Activity.created_at.desc()).limit(6)).all()
    active = recommendations.listing(session, owner_id, ["active", "accepted"])

    return schemas.Dashboard(
        profile={name: getattr(user, name) for name in schemas.Profile.model_fields},
        today=today, timezone=zone.key,
        stats=schemas.DashboardStats(
            study_minutes=sum(seconds.values()) // 60, documents=total_documents, assessments_completed=len(attempts),
            average_score=_mean(first) if first else None, goals_completed=sum(g.status == "completed" for g in all_goals),
            streak_days=_streak(set(seconds) | set(tests), today), notes=count(Note),
            upcoming_tasks=count(StudyTask, StudyTask.completed_at.is_(None), StudyTask.scheduled_at >= clock.day_start(today, zone)),
        ),
        goals=[g for g in all_goals if g.start_date <= today and (g.status != "completed" or g.deadline == today)][:5],
        tasks=session.scalars(pending.order_by(StudyTask.scheduled_at).limit(5)).all(),
        documents=documents, attempts=summarise(session, attempts[::-1][:5]),
        week=_days(seconds, tests, today - timedelta(days=6), today, all_days=True),
        subjects=all_subjects, activities=activity.describe(session, owner_id, recent), recommendation=active[0] if active else None,
        onboarding=[
            {"key": "subject", "done": bool(all_subjects)}, {"key": "document", "done": count(Document) > 0}, {"key": "assessment", "done": bool(attempts)},
        ],
    )


def analytics(session: Session, owner_id: UUID) -> schemas.Analytics:
    zone = preferences.zone_of(session, owner_id)
    today = clock.local_day(clock.now(), zone)
    seconds, attempts = _seconds_by_day(session, owner_id, zone), quizzes.submitted_attempts(session, owner_id)
    tests = Counter(clock.local_day(a.submitted_at, zone) for a in attempts)
    active, first = set(seconds) | set(tests), [a for a in attempts if not a.is_retry]

    monday = today - timedelta(days=today.weekday())
    week_starts = [monday - timedelta(weeks=i) for i in range(11, -1, -1)]
    month_numbers = [today.year * 12 + today.month - 1 - i for i in range(5, -1, -1)]
    month_starts = [date(n // 12, n % 12 + 1, 1) for n in month_numbers]
    by_week, by_month = Counter(), Counter()
    for day, amount in seconds.items():
        by_week[day - timedelta(days=day.weekday())] += amount
        by_month[day.replace(day=1)] += amount

    answers = quizzes.evidence(session, owner_id)
    by_subject = subjects.group_by(answers, "subject_id")
    topics = [
        schemas.TopicAccuracy(title=group[-1]["title"], subject_id=group[-1]["subject_id"], **subjects.accuracy(group).model_dump())
        for group in subjects.group_by(answers, "topic").values()
    ]
    compared = len(first) >= 2 * COMPARE
    return schemas.Analytics(
        today=today, days=_days(seconds, tests, today - timedelta(days=HEATMAP_DAYS - 1), today),
        weeks=[schemas.Period(start=s, minutes=by_week[s] // 60) for s in week_starts],
        months=[schemas.Period(start=s, minutes=by_month[s] // 60) for s in month_starts],
        scores=[
            schemas.ScorePoint(attempt_id=a.id, title=a.quiz.title, percent=percent(a.score, a.total_marks), is_retry=a.is_retry, submitted_at=a.submitted_at)
            for a in attempts[-50:]
        ],
        subjects=[
            schemas.SubjectAccuracy(id=s.id, name=s.name, **s.accuracy.model_dump())
            for s in subjects.listing(session, owner_id) if s.id in by_subject
        ],
        topics=sorted(topics, key=lambda t: (t.percent is None, t.percent or 0, t.title)),
        goals=dict(Counter(g.status for g in goals.listing(session, owner_id))),
        active_days=sum(today - timedelta(days=27) <= d <= today for d in active), streak_days=_streak(active, today),
        improvement=schemas.Improvement(recent=_mean(first[-COMPARE:]), previous=_mean(first[-2 * COMPARE : -COMPARE])) if compared else None,
        attempts_needed=max(0, 2 * COMPARE - len(first)),
    )
