"""Placement rounds: timed tests, AI interviews and discussions, and the analysis across them."""

import secrets
from collections import defaultdict
from datetime import timedelta
from uuid import UUID, uuid5

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.core import clock
from backend.app.core.errors import ApiError
from backend.app.models.placement import PlacementRound, Resume, WatchedVideo
from backend.app.repositories import owned
from backend.app.schemas import placement as schemas
from backend.app.services import activity
from backend.app.services.ai import connect_gemini, reporting_ai_errors
from services import interviewer, placement_bank
from services.text_extract import FILE_TYPES, UnreadableFile, extract, file_type_of

TITLES = {"aptitude": "Aptitude test", "assessment": "Technical assessment", **{kind: r.title for kind, r in interviewer.ROUNDS.items()}}
TIME_LIMITS = {"aptitude": 20 * 60, "assessment": 15 * 60}
GRACE = 30  # seconds for a slow connection
GD_TOPICS = [
    "Will artificial intelligence create more engineering jobs than it removes?", "Should internships be compulsory for every engineering student?",
    "Is remote work good for new graduates?", "Electric vehicles in India: are we ready?", "Are marks a good measure of ability?",
    "Start-up or established company: where should a fresher begin?", "Should social media be limited for students?", "How can engineers help villages with water problems?",
]
RESUME_WORDS = 30
VIDEO_SPACE = UUID("5f1c2f0e-5f43-4d57-9f6c-1f2f6c0b7a11")
TEST_ADVICE = ("Review the explanations of the questions you missed.", "Take this test again and work on this section first.")
AREAS_SHOWN = 4
RECENT = 3  # Completed rounds of each type that count in the analysis


# --- Resume ---

def _info(resume: Resume | None) -> schemas.ResumeInfo | None:
    return resume and schemas.ResumeInfo(filename=resume.filename, words=len(resume.text.split()), preview=resume.text[:600], updated_at=resume.updated_at)


def read_resume(session: Session, owner_id: UUID) -> schemas.ResumeInfo | None:
    return _info(session.get(Resume, owner_id))


def save_resume(session: Session, owner_id: UUID, filename: str, content: bytes, max_pages: int) -> schemas.ResumeInfo:
    try:
        file_type = file_type_of(filename)
        if file_type not in FILE_TYPES:
            raise UnreadableFile("unsupported_type", "Use a PDF, DOCX or TXT file.")
        text, _ = extract(content, file_type, max_pages)
    except UnreadableFile as exc:
        raise ApiError(422, exc.code, str(exc)) from exc
    if len(text.split()) < RESUME_WORDS:
        raise ApiError(422, "too_short", "This file has very little text. Upload your full resume.")
    name = "".join(ch for ch in filename.replace("\\", "/").rsplit("/", 1)[-1] if ch.isprintable())[:255] or "resume"
    resume = session.get(Resume, owner_id) or Resume(owner_id=owner_id)
    resume.filename, resume.text, resume.updated_at = name, text[:20_000], clock.now()
    session.add(resume)
    session.commit()
    return _info(resume)


def remove_resume(session: Session, owner_id: UUID) -> None:
    session.execute(delete(Resume).where(Resume.owner_id == owner_id))
    session.commit()


# --- Rounds ---

def _find(session: Session, owner_id: UUID, round_id: UUID) -> PlacementRound:
    return owned.get(session, PlacementRound, owner_id, round_id, "Round")


def _open(session: Session, owner_id: UUID, round_id: UUID, test: bool) -> PlacementRound:
    item = _find(session, owner_id, round_id)
    if item.status != "open":
        raise ApiError(409, "already_completed", "This round is already finished.")
    if (item.kind in TIME_LIMITS) != test:
        raise ApiError(409, "wrong_round", "This round works in another way.")
    return item


def _answers_left(item: PlacementRound) -> int:
    if item.kind in TIME_LIMITS:
        return 0
    return max(0, interviewer.ROUNDS[item.kind].turns - sum(t["speaker"] == "You" for t in item.turns))


def _detail(item: PlacementRound) -> schemas.RoundDetail:
    left = None
    if item.time_limit and item.status == "open":
        left = max(0, item.time_limit - int((clock.now() - item.started_at).total_seconds()))
    return schemas.RoundDetail(
        **schemas.RoundSummary.model_validate(item).model_dump(), topic=item.topic, questions=item.questions, turns=item.turns,
        answers_left=_answers_left(item), seconds_left=left, report=item.report,
    )


def read(session: Session, owner_id: UUID, round_id: UUID) -> schemas.RoundDetail:
    return _detail(_find(session, owner_id, round_id))


def _context(session: Session, item: PlacementRound) -> dict:
    resume = session.get(Resume, item.owner_id)
    return {"role": item.role, "track": item.track, "topic": item.topic, "resume": resume.text if resume and item.kind != "gd" else ""}


def _speak(session: Session, item: PlacementRound, turns: list[dict], api_key: str) -> list[dict]:
    gemini, context = connect_gemini(api_key), _context(session, item)
    with reporting_ai_errors():
        if item.kind == "gd":
            return interviewer.discuss(gemini, context["role"], context["track"], context["topic"], turns)
        return interviewer.next_question(gemini, item.kind, **context, turns=turns)


def start(session: Session, owner_id: UUID, request: schemas.RoundRequest, api_key: str) -> schemas.RoundDetail:
    if request.track not in placement_bank.TRACKS:
        raise ApiError(422, "unknown_track", "Choose one of the listed branches.")
    item = PlacementRound(
        owner_id=owner_id, kind=request.kind, title=TITLES[request.kind], track=request.track, role=request.role, topic="",
        status="open", questions=[], turns=[], time_limit=TIME_LIMITS.get(request.kind), started_at=clock.now(),
    )
    if request.kind == "aptitude":
        item.questions = placement_bank.aptitude_test(secrets.randbits(32))
    elif request.kind == "assessment":
        item.questions = placement_bank.technical_test(secrets.randbits(32), request.track)
        item.title = f"{item.title}: {request.track}"
    else:
        connect_gemini(api_key)
        if interviewer.ROUNDS[request.kind].needs_resume and session.get(Resume, owner_id) is None:
            raise ApiError(409, "resume_needed", "Upload your resume first, so the questions can be about you.")
        if request.kind == "gd":
            item.topic = request.topic or secrets.choice(GD_TOPICS)
            item.title = f"{item.title}: {item.topic}"[:300]
        item.turns = _speak(session, item, [], api_key)
        item.started_at = clock.now()
    session.add(item)
    session.commit()
    return _detail(item)


def answer(session: Session, owner_id: UUID, round_id: UUID, text: str, api_key: str) -> schemas.RoundDetail:
    """Add the student's answer and the next question. If the AI fails, nothing is saved and the student can send it again."""
    item = _open(session, owner_id, round_id, test=False)
    if not _answers_left(item):
        raise ApiError(409, "no_answers_left", "You have answered every question. Finish the round to see your analysis.")
    turns = [*item.turns, {"speaker": "You", "text": text}]
    item_left = _answers_left(item) - 1
    item.turns = turns + (_speak(session, item, turns, api_key) if item_left else [])
    session.commit()
    return _detail(item)


def _complete(session: Session, item: PlacementRound, report: dict, score: int) -> schemas.RoundDetail:
    item.report, item.score, item.status, item.completed_at = report, score, "completed", clock.now()
    activity.record(session, item.owner_id, "placement_completed", "placement", item.id)
    session.commit()
    return _detail(item)


def finish(session: Session, owner_id: UUID, round_id: UUID, api_key: str) -> schemas.RoundDetail:
    item = _open(session, owner_id, round_id, test=False)
    if not any(t["speaker"] == "You" for t in item.turns):
        raise ApiError(409, "nothing_to_review", "Answer at least one question first.")
    gemini = connect_gemini(api_key)
    with reporting_ai_errors():
        report = interviewer.review(gemini, item.kind, **_context(session, item), turns=item.turns)
    return _complete(session, item, report, round(sum(a["score"] for a in report["areas"]) / len(report["areas"])))


def submit(session: Session, owner_id: UUID, round_id: UUID, answers: list[int | None]) -> schemas.RoundDetail:
    item = _open(session, owner_id, round_id, test=True)
    if len(answers) != len(item.questions):
        raise ApiError(422, "wrong_length", "Send one answer, or null, for every question.")
    seconds = int((clock.now() - item.started_at).total_seconds())
    marked = [{**q, "chosen": chosen, "correct": chosen == q["answer"]} for q, chosen in zip(item.questions, answers)]
    sections = defaultdict(list)
    for q in marked:
        sections[q["section"]].append(q["correct"])
    areas = [{"name": name, "score": round(100 * sum(r) / len(r)), "correct": sum(r), "total": len(r)} for name, r in sections.items()]
    missed = sorted((a for a in areas if a["correct"] < a["total"]), key=lambda a: a["score"])
    right = sum(q["correct"] for q in marked)
    report = {
        "areas": areas, "questions": marked, "correct": right, "total": len(marked), "unanswered": answers.count(None),
        "seconds": seconds, "over_time": seconds > item.time_limit + GRACE,
        "strengths": [f"{a['name']}: {a['correct']} of {a['total']} right" for a in areas if a["score"] >= 75],
        "improvements": [{"area": a["name"], "advice": f"{a['correct']} of {a['total']} right. {TEST_ADVICE[0]}", "practice": TEST_ADVICE[1]} for a in missed[:4]],
    }
    return _complete(session, item, report, round(100 * right / len(marked)))


def remove(session: Session, owner_id: UUID, round_id: UUID) -> None:
    session.delete(_find(session, owner_id, round_id))
    session.commit()


# --- Analysis ---

def overview(session: Session, owner_id: UUID) -> schemas.Overview:
    rounds = list(session.scalars(select(PlacementRound).where(PlacementRound.owner_id == owner_id).order_by(PlacementRound.started_at.desc())))
    done = defaultdict(list)
    for item in rounds:
        if item.status == "completed":
            done[item.kind].append(item)
    kinds = [
        schemas.KindResult(
            kind=kind, title=title, completed=len(done[kind]), latest=done[kind][0].score if done[kind] else None,
            best=max((r.score for r in done[kind]), default=None), change=done[kind][0].score - done[kind][1].score if len(done[kind]) > 1 else None,
        )
        for kind, title in TITLES.items()
    ]
    areas, advice = [], {}
    for kind, items in done.items():
        scores = defaultdict(list)
        for item in items[:RECENT]:
            for area in item.report["areas"]:
                scores[area["name"]].append(area["score"])
            for tip in item.report["improvements"]:
                advice.setdefault((kind, tip["area"]), tip)
        areas += [schemas.AreaResult(kind=kind, name=name, score=round(sum(v) / len(v)), rounds=len(v)) for name, v in scores.items()]
    areas.sort(key=lambda a: a.score)
    plan = [
        schemas.Advice(kind=a.kind, area=a.name, score=a.score, advice=advice[a.kind, a.name]["advice"], practice=advice[a.kind, a.name]["practice"])
        for a in areas if (a.kind, a.name) in advice and a.score < 80
    ]
    latest = [k.latest for k in kinds if k.latest is not None]
    return schemas.Overview(
        kinds=kinds, average=round(sum(latest) / len(latest)) if latest else None, strongest=[a for a in areas[::-1] if a.score >= 70][:AREAS_SHOWN],
        weakest=[a for a in areas if a.score < 70][:AREAS_SHOWN], plan=plan[:5], rounds=rounds[:20], tracks=placement_bank.TRACKS, resume=read_resume(session, owner_id),
    )


# --- Lectures ---

def watched(session: Session, owner_id: UUID) -> list[str]:
    return list(session.scalars(select(WatchedVideo.video_id).where(WatchedVideo.owner_id == owner_id).order_by(WatchedVideo.watched_at)))


def set_watched(session: Session, owner_id: UUID, video_id: str, value: bool) -> None:
    row = session.get(WatchedVideo, (owner_id, video_id))
    if value and row is None:
        session.add(WatchedVideo(owner_id=owner_id, video_id=video_id))
        event = uuid5(VIDEO_SPACE, video_id)
        if not activity.was_recorded(session, owner_id, "video_watched", event):  # Points count once for each lecture.
            activity.record(session, owner_id, "video_watched", "video", event)
    elif not value and row is not None:
        session.delete(row)
    session.commit()
