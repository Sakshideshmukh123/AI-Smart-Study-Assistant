"""Practice quizzes, progress, and the Exam Coach agent team."""

import json

import pytest

from backend.app.agents.coach import CoachTools, decide, run_coach
from services.gemini_service import GeminiError, GeminiService
from services.mastery import topic_results
from services.quiz_builder import BLANK, build_quiz, write_quiz
from services.evidence_map import build_evidence_map
from services.smart_plan import build_days, rank_gaps, review_shares, share_sessions
from tests.test_api import ALICE, BOB, auth, client, migrated_database, profiles  # noqa: F401 (fixtures)
from tests.test_api_study import library  # noqa: F401


@pytest.fixture
def topics(documents):
    return build_evidence_map(documents["Syllabus"], documents["PYQ Papers"], documents["Faculty Notes"])["topics"]


class FakeGemini:
    def __init__(self, reply):
        self.reply = reply

    def ask(self, prompt, system=""):
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def answer_key(client, quiz_id):  # noqa: F811
    from sqlalchemy.orm import Session
    from uuid import UUID
    from backend.app.models.quiz import Quiz

    with Session(client.app.state.engine) as session:
        return [q["answer"] for q in session.get(Quiz, UUID(quiz_id)).questions]


def make_quiz(client, user=ALICE, **body):  # noqa: F811
    return client.post("/api/v1/quizzes", json=body, headers=auth(user))


def submit(client, quiz_id, answers, user=ALICE):  # noqa: F811
    return client.post(f"/api/v1/quizzes/{quiz_id}/answers", json={"answers": answers}, headers=auth(user))


# --- Quiz questions ---

@pytest.mark.parametrize("seed", range(25))
def test_every_question_comes_from_the_notes(topics, documents, seed):
    notes = " ".join(" ".join(d["text"] for d in documents["Faculty Notes"].values()).split())
    quiz = build_quiz(topics, None, 15, seed)
    assert len(quiz) >= 5
    for q in quiz:
        answer = q["options"][q["answer"]]
        assert BLANK in q["question"] and q["explanation"] in notes
        assert answer.lower() in q["explanation"].lower() and answer.lower() not in q["question"].lower()
        assert len({o.lower() for o in q["options"]}) == 4
        for short, full in (("PCA", "Principal Component Analysis"), ("SVM", "Support Vector Machines")):
            assert not {short, full} <= set(q["options"])


def test_gemini_questions_without_proof_are_dropped(topics):
    good = {"note": 0, "question": "What?", "options": ["a", "b", "c", "d"], "answer": 1}
    key = next(t for t in topics if t["passages"])
    first = build_first_passage(topics)
    reply = [{**good, "quote": first[:40]}, {**good, "quote": "This sentence is not in the notes"}, {**good, "answer": 9, "quote": first[:40]}, "junk"]
    assert key and len(write_quiz(FakeGemini("```json\n" + json.dumps(reply) + "\n```"), topics, None, 5)) == 1
    with pytest.raises(GeminiError, match="proven"):
        write_quiz(FakeGemini(json.dumps(reply[1:])), topics, None, 5)
    with pytest.raises(GeminiError, match="could be read"):
        write_quiz(FakeGemini("Sorry, no."), topics, None, 5)


def build_first_passage(topics):
    from services.quiz_builder import choose_topics

    return choose_topics(topics)[0]["passages"][0]["text"]


def test_levels_need_enough_recent_answers():
    marks = lambda *m: [{"topic": "t", "correct": bool(x)} for x in m]  # noqa: E731
    assert topic_results(marks(0, 0))["t"]["level"] == "too_few"
    assert topic_results(marks(0, 1, 0))["t"]["level"] == "weak"
    assert topic_results(marks(*[0] * 10, *[1] * 10))["t"] == {"correct": 10, "answered": 10, "level": "strong"}


# --- API ---

def test_quiz_hides_answers_then_marks_them(library):  # noqa: F811
    quiz = make_quiz(library, count=5).json()
    assert quiz["mode"] == "notes" and set(quiz["questions"][0]) == {"topic_title", "question", "options"}
    key = answer_key(library, quiz["id"])
    answers = [key[0], *[(k + 1) % 4 for k in key[1:-1]], None]
    result = submit(library, quiz["id"], answers).json()
    assert (result["correct"], result["total"]) == (1, len(key))
    assert result["questions"][0]["filename"] == "Faculty_Notes_Machine_Learning.pdf"
    assert submit(library, quiz["id"], key).status_code == 409


def test_quiz_results_change_the_evidence_map(library):  # noqa: F811
    read = lambda: {t["title"]: t for t in library.get("/api/v1/analysis/evidence-map", headers=auth()).json()["topics"]}  # noqa: E731
    before = read()["Decision Trees"]
    assert before["quiz"]["level"] == "not_tested" and before["priority"] == "study_first" and before["can_quiz"]
    for _ in range(2):
        quiz = make_quiz(library, topic=before["key"], count=5).json()
        submit(library, quiz["id"], answer_key(library, quiz["id"]))
    after = read()["Decision Trees"]
    assert after["quiz"]["level"] == "strong" and after["priority"] == "review"
    papers_only = library.get("/api/v1/analysis/evidence-map?use_quizzes=false", headers=auth()).json()["topics"]
    assert all(t["quiz"]["answered"] == 0 for t in papers_only)
    progress = library.get("/api/v1/progress", headers=auth()).json()
    assert len(progress["quizzes"]) == 2 and progress["topics"][0]["title"] == "Decision Trees"


def test_quizzes_are_private(library):  # noqa: F811
    quiz = make_quiz(library).json()
    assert submit(library, quiz["id"], [0] * len(quiz["questions"]), user=BOB).status_code == 404
    assert library.get("/api/v1/progress", headers=auth(BOB)).json() == {"quizzes": [], "topics": []}
    assert library.post("/api/v1/quizzes", json={}).status_code == 401


def test_quiz_errors_are_explained(library):  # noqa: F811
    assert make_quiz(library, topic="no such topic").json()["error"]["code"] == "topic_not_found"
    assert make_quiz(library, use_ai=True).json()["error"]["code"] == "ai_not_configured"
    assert make_quiz(library, user=BOB).json()["error"]["code"] == "not_enough_notes"
    quiz = make_quiz(library).json()
    assert submit(library, quiz["id"], [0]).json()["error"]["code"] == "wrong_answer_count"
    assert submit(library, quiz["id"], [7] * len(quiz["questions"])).status_code == 422


# --- Planning ---

@pytest.mark.parametrize("sessions", [9, 10, 14, 28, 200])
def test_plan_uses_all_time_and_covers_asked_topics(topics, sessions):
    gaps, found = rank_gaps(topics, 3), []
    for _ in range(3):
        shares = share_sessions(gaps, sessions, found)
        problems = review_shares(gaps, shares, sessions)
        found += problems
        if not problems:
            break
    assert problems == []
    days = build_days(gaps, shares, 1, sessions)
    assert sum(s["minutes"] for d in days for s in d["sessions"]) == sessions * 30


def test_one_topic_cannot_take_most_of_the_time():
    gap = lambda key, weight: {"key": key, "title": key, "asked": 1, "weight": weight}  # noqa: E731
    gaps = [gap("a", 9), gap("b", 1), gap("c", 1), gap("d", 1)]
    first = share_sessions(gaps, 20, [])
    problems = review_shares(gaps, first, 20)
    assert [p["kind"] for p in problems] == ["too_much"]
    assert review_shares(gaps, share_sessions(gaps, 20, problems), 20) == []


# --- Agents ---

def run(topics, days=5, hours=1, papers=3, gemini=None, save=lambda q: {"id": "1"}):
    return list(run_coach(CoachTools(lambda: (topics, papers), save, gemini), days, hours))


def order(events):
    return [e["agent"] for e in events if e["type"] == "agent_finished"]


def test_reviewer_sends_a_weak_plan_back(topics):
    events = run(topics)
    assert order(events) == ["knowledge", "skill_gap", "planner", "reviewer", "planner", "reviewer", "assessment"]
    reviews = [e["summary"] for e in events if e.get("agent") == "reviewer" and e["type"] == "agent_finished"]
    assert reviews[0].startswith("Sent back.") and reviews[1].startswith("Passed.")
    assert events[-1]["type"] == "result" and events[-1]["warnings"] == [] and len(events[-1]["plan"]) == 5


def test_too_little_time_is_a_warning_not_a_hidden_gap(topics):
    result = run(topics, days=1)[-1]
    assert result["drafts"] == 3 and "the plan skips 7" in result["warnings"][0]


def test_tutor_runs_only_with_gemini_and_its_failure_is_shown(topics):
    assert run(topics, gemini=FakeGemini("Simple text"))[-1]["lesson"]["text"] == "Simple text"
    events = run(topics, gemini=FakeGemini(GeminiError("quota exceeded")))
    failed = next(e for e in events if e["type"] == "agent_finished" and e["agent"] == "tutor")
    assert (failed["status"], failed["summary"]) == ("failed", "quota exceeded")
    assert events[-1]["type"] == "result" and events[-1]["lesson"] is None and events[-1]["plan"]


def test_empty_library_and_crashes_end_cleanly(topics):
    events = run([], papers=0)
    assert order(events) == ["knowledge"] and events[-1]["plan"] == []

    def broken(_):
        raise RuntimeError("secret detail")

    last = run(topics, save=broken)[-1]
    assert last["type"] == "error" and "secret" not in last["message"]


def test_supervisor_starts_with_the_documents():
    assert decide({}, True)[0] == "knowledge"


def test_api_streams_events_and_the_quiz_can_be_taken(library, monkeypatch):  # noqa: F811
    monkeypatch.setattr(GeminiService, "is_connected", False)
    response = library.post("/api/v1/coach/runs", json={"days": 5, "hours": 1}, headers=auth())
    events = [json.loads(line) for line in response.text.splitlines()]
    assert events[0]["type"] == "team" and events[-1]["type"] == "result"
    quiz = events[-1]["quiz"]
    assert "answer" not in quiz["questions"][0]
    assert submit(library, quiz["id"], answer_key(library, quiz["id"])).json()["correct"] == len(quiz["questions"])
    assert library.post("/api/v1/coach/runs", json={}).status_code == 401
    assert library.post("/api/v1/coach/runs", json={"days": 0}, headers=auth()).status_code == 422
