"""Streaks, points and badges. Everything is counted from the activity log, so nothing can be claimed without doing it."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core import clock
from backend.app.models.activity import Activity
from backend.app.models.placement import PlacementRound
from backend.app.schemas import placement as schemas
from backend.app.services import preferences

POINTS = {"placement_completed": 40, "assessment_completed": 20, "session_completed": 15, "video_watched": 10, "topic_completed": 10, "note_saved": 5, "document_uploaded": 5}
# A streak needs real study. Saving a note or a file alone does not keep it.
STUDY = {"placement_completed", "assessment_completed", "session_completed", "video_watched", "topic_completed"}
DAILY_CAP = 5  # How many events of one type earn points on one day
DAILY_GOAL = 50
LEVEL_POINTS = 250


def streaks(days: set[date], today: date) -> tuple[int, int]:
    """(current, longest). Today can still be open, so a streak that reached yesterday is alive."""
    longest = run = 0
    previous = None
    for day in sorted(days):
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        longest, previous = max(longest, run), day
    alive = previous is not None and today - previous <= timedelta(days=1)
    return (run if alive else 0), longest


def summary(session: Session, owner_id: UUID) -> schemas.Rewards:
    zone = preferences.zone_of(session, owner_id)
    today = clock.local_day(clock.now(), zone)
    query = select(Activity.activity_type, Activity.created_at).where(Activity.owner_id == owner_id, Activity.activity_type.in_(POINTS))
    per_day: dict[date, Counter] = defaultdict(Counter)
    for kind, moment in session.execute(query):
        per_day[clock.local_day(moment, zone)][kind] += 1
    earned = {day: sum(POINTS[k] * min(n, DAILY_CAP) for k, n in counts.items()) for day, counts in per_day.items()}
    studied = {day for day, counts in per_day.items() if STUDY & counts.keys()}
    totals = sum(per_day.values(), Counter())
    points, (streak, longest) = sum(earned.values()), streaks(studied, today)
    kinds, best = session.execute(
        select(func.count(PlacementRound.kind.distinct()), func.max(PlacementRound.score)).where(PlacementRound.owner_id == owner_id, PlacementRound.status == "completed")
    ).one()

    badges = [
        ("first_step", "First step", "Study on one day", len(studied), 1),
        ("streak_3", "Warming up", "Keep a 3-day streak", longest, 3),
        ("streak_7", "Full week", "Keep a 7-day streak", longest, 7),
        ("streak_30", "Unstoppable", "Keep a 30-day streak", longest, 30),
        ("quizzes_10", "Quiz regular", "Finish 10 quizzes", totals["assessment_completed"], 10),
        ("topics_25", "Syllabus explorer", "Complete 25 topics", totals["topic_completed"], 25),
        ("videos_20", "Keen viewer", "Watch 20 lectures", totals["video_watched"], 20),
        ("placement_1", "Interview ready", "Finish your first placement round", totals["placement_completed"], 1),
        ("placement_all", "All-rounder", "Finish all 7 placement rounds", kinds, 7),
        ("placement_80", "Job-ready score", "Score 80 in a placement round", best or 0, 80),
    ]
    return schemas.Rewards(
        streak_days=streak, longest_streak=longest, active_today=today in studied, points=points, level=points // LEVEL_POINTS + 1,
        level_points=points % LEVEL_POINTS, level_target=LEVEL_POINTS, today_points=earned.get(today, 0), daily_goal=DAILY_GOAL,
        week=[{"date": day, "active": day in studied} for day in (today - timedelta(days=i) for i in range(6, -1, -1))],
        badges=[{"key": k, "title": t, "text": x, "progress": min(n, target), "target": target, "earned": n >= target} for k, t, x, n, target in badges],
    )
