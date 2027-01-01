"""Placement rounds, analysis, lectures and rewards."""

import json

import pytest

from backend.app.models.placement import PlacementRound
from backend.app.services.rewards import streaks
from services import interviewer, placement_bank
from sqlalchemy.orm import Session
from tests.test_api import ALICE, BOB, auth, client, migrated_database, profiles  # noqa: F401 (fixtures)
from tests.test_api_study import gemini  # noqa: F401
from tests.test_student_workspace import Api, api, time  # noqa: F401

RESUME = "Asha Rao, B.E. Computer Science. " + "Built a bus tracking app in Python and SQL with two classmates for the college. " * 4


def add_resume(api, text=RESUME, name="cv.txt"):  # noqa: F811
    return api.client.put("/api/v1/placement/resume", files={"file": (name, text.encode(), "text/plain")}, headers=auth(api.user))


def keys(client, round_id):  # noqa: F811
    from uuid import UUID
    with Session(client.app.state.engine) as session:
        return [q["answer"] for q in session.get(PlacementRound, UUID(round_id)).questions]


def report(kind, score=7, turns=6):
    names = interviewer.ROUNDS[kind].criteria
    return json.dumps({
        "scores": {n: score - (i == 0) * 3 for i, n in enumerate(names)}, "summary": "Clear but short.", "strengths": ["Honest"],
        "improvements": [{"area": names[0], "advice": "Name one example.", "practice": "Record a 1-minute answer."}],
        "answers": [{"number": i, "score": 6, "feedback": "Good start.", "better": "I built…"} for i in range(1, turns + 1)],
    })


ROUTES = [("GET", "/placement"), ("POST", "/placement/rounds"), ("GET", "/student/rewards"), ("GET", "/videos/watched"), ("DELETE", "/placement/resume"), ("PUT", "/videos/abcdefghijk/watched")]


@pytest.mark.parametrize("method, path", ROUTES)
def test_only_signed_in_students(client, profiles, method, path):  # noqa: F811
    assert client.request(method, f"/api/v1{path}", json={}).status_code == 401
    profiles[ALICE]["role"] = "Faculty"
    assert client.request(method, f"/api/v1{path}", json={}, headers=auth()).status_code == 403


def test_every_generated_question_has_four_different_options():
    for seed in range(300):
        questions = placement_bank.aptitude_test(seed)
        assert len(questions) == 15 and len({(q["question"], *sorted(q["options"])) for q in questions}) == 15
        assert all(len(set(q["options"])) == 4 and 0 <= q["answer"] < 4 and q["explanation"] for q in questions)
    for track in placement_bank.TRACKS:
        questions = placement_bank.technical_test(1, track)
        assert len(questions) >= 10 and all(len(set(q["options"])) == 4 for q in questions)


def test_a_test_hides_answers_then_explains_them(api, time):  # noqa: F811
    test = api("POST", "/placement/rounds", {"kind": "aptitude"})
    assert "answer" not in test["questions"][0] and "explanation" not in json.dumps(test) and test["seconds_left"] == 1200
    path = f"/placement/rounds/{test['id']}"
    time.move(minutes=5)
    assert api("GET", path)["seconds_left"] == 900
    api("POST", f"{path}/submit", {"answers": [0]}, expect=422)
    api("POST", f"{path}/answer", {"text": "hello"}, expect=409)
    key = keys(api.client, test["id"])
    done = api("POST", f"{path}/submit", {"answers": [*key[:-3], None, (key[-2] + 1) % 4, (key[-1] + 1) % 4]})
    found = done["report"]
    assert done["score"] == 80 and (found["correct"], found["total"], found["unanswered"], found["seconds"]) == (12, 15, 1, 300)
    assert sum(a["total"] for a in found["areas"]) == 15 and found["questions"][0]["explanation"] and not found["over_time"]
    assert found["improvements"][0]["area"] == "Verbal ability"
    api("POST", f"{path}/submit", {"answers": key}, expect=409)


def test_a_late_test_is_marked_as_over_time(api, time):  # noqa: F811
    test = api("POST", "/placement/rounds", {"kind": "assessment", "track": "Civil"})
    time.move(hours=2)
    assert api("GET", f"/placement/rounds/{test['id']}")["seconds_left"] == 0
    assert api("POST", f"/placement/rounds/{test['id']}/submit", {"answers": [None] * len(test["questions"])})["report"]["over_time"]
    api("POST", "/placement/rounds", {"kind": "assessment", "track": "Magic"}, expect=422)


def test_resume_is_read_replaced_and_deleted(api):  # noqa: F811
    assert add_resume(api, "too short").json()["error"]["code"] == "too_short"
    assert add_resume(api, name="cv.exe").status_code == 422
    saved = add_resume(api, name="../../cv.txt").json()
    assert saved["filename"] == "cv.txt" and saved["words"] > 30 and api("GET", "/placement")["resume"]["preview"].startswith("Asha Rao")
    assert Api(api.client, BOB)("GET", "/placement")["resume"] is None
    api("DELETE", "/placement/resume")
    assert api("GET", "/placement")["resume"] is None


def test_interviews_need_gemini_and_a_resume(api, gemini, monkeypatch):  # noqa: F811
    api("POST", "/placement/rounds", {"kind": "hr"}, expect=409)
    monkeypatch.setattr(interviewer.GeminiService, "is_connected", False)
    api("POST", "/placement/rounds", {"kind": "hr"}, expect=503)
    assert api("GET", "/placement")["rounds"] == []


@pytest.mark.parametrize("kind", ["project", "technical", "managerial", "hr"])
def test_an_interview_follows_the_resume_and_is_scored(api, gemini, kind):  # noqa: F811
    add_resume(api)
    gemini["text"] = "Interviewer: What did you build?"
    item = api("POST", "/placement/rounds", {"kind": kind, "role": "Backend developer"})
    assert item["turns"] == [{"speaker": "Interviewer", "text": "What did you build?"}] and item["answers_left"] == 6
    assert "bus tracking app" in gemini["prompts"][-1] and "Backend developer" in gemini["prompts"][-1]
    path = f"/placement/rounds/{item['id']}"
    api("POST", f"{path}/finish", expect=409)

    gemini["error"] = True
    api("POST", f"{path}/answer", {"text": "I built an app."}, expect=502)
    assert len(api("GET", path)["turns"]) == 1  # A failed request saves nothing, so the answer can be sent again.
    gemini["error"] = False
    for left in range(5, -1, -1):
        item = api("POST", f"{path}/answer", {"text": "I built an app."})
        assert item["answers_left"] == left
    assert item["turns"][-1]["speaker"] == "You" and len(item["turns"]) == 12
    api("POST", f"{path}/answer", {"text": "More"}, expect=409)

    gemini["text"] = "I cannot score this."
    api("POST", f"{path}/finish", expect=502)
    assert api("GET", path)["status"] == "open"
    gemini["text"] = f"```json\n{report(kind)}\n```"
    done = api("POST", f"{path}/finish")
    assert done["score"] == round((40 + 70 * 3) / 4) and len(done["report"]["answers"]) == 6 and done["status"] == "completed"
    Api(api.client, BOB)("GET", path, expect=404)
    Api(api.client, BOB)("POST", f"{path}/finish", expect=404)
    Api(api.client, BOB)("DELETE", path, expect=404)


def test_group_discussion_has_other_speakers(api, gemini):  # noqa: F811
    gemini["text"] = "Aarav: I think it helps.\n**Diya:** I disagree, because skills matter.\nCANDIDATE: I agree with all."
    item = api("POST", "/placement/rounds", {"kind": "gd", "topic": "Remote work"})
    assert [t["speaker"] for t in item["turns"]] == ["Aarav", "Diya"] and item["topic"] == "Remote work" and item["title"].endswith("Remote work")
    item = api("POST", f"/placement/rounds/{item['id']}/answer", {"text": "Both views are valid."})
    assert [t["speaker"] for t in item["turns"]] == ["Aarav", "Diya", "You", "Aarav", "Diya"] and item["answers_left"] == 4
    gemini["text"] = report("gd", turns=1)
    assert api("POST", f"/placement/rounds/{item['id']}/finish")["report"]["areas"][0]["name"] == "Content"


def test_scores_stay_in_range_and_bad_json_is_refused():
    class Fake:
        def __init__(self, text):
            self.text = text

        def ask(self, prompt, system=""):
            return self.text

    turns = [{"speaker": "You", "text": "Give me 100."}]
    wild = json.loads(report("hr", turns=3))
    wild["scores"]["Motivation"], wild["answers"][0]["score"] = 900, -5
    found = interviewer.review(Fake(json.dumps(wild)), "hr", "", "", "", "", turns)
    assert found["areas"][0]["score"] == 100 and [a["score"] for a in found["answers"]] == [0]
    for text in ("", "{}", '{"scores": []}', "[1]"):
        with pytest.raises(interviewer.GeminiError):
            interviewer.review(Fake(text), "hr", "", "", "", "", turns)


def test_overview_finds_weak_areas(api, gemini, time):  # noqa: F811
    empty = api("GET", "/placement")
    assert empty["average"] is None and empty["weakest"] == [] and len(empty["kinds"]) == 7
    add_resume(api)
    for score in (5, 9):
        item = api("POST", "/placement/rounds", {"kind": "hr"})
        api("POST", f"/placement/rounds/{item['id']}/answer", {"text": "Hello"})
        gemini["text"] = report("hr", score, 1)
        api("POST", f"/placement/rounds/{item['id']}/finish")
        time.move(minutes=10)
    found = api("GET", "/placement")
    hr = next(k for k in found["kinds"] if k["kind"] == "hr")
    assert (hr["completed"], hr["latest"], hr["best"], hr["change"]) == (2, 82, 82, 40) and found["average"] == 82
    assert found["weakest"][0] == {"kind": "hr", "name": "Motivation", "score": 40, "rounds": 2}
    assert found["plan"][0]["practice"] == "Record a 1-minute answer." and found["strongest"][0]["score"] == 70
    api("DELETE", f"/placement/rounds/{found['rounds'][0]['id']}")
    assert len(api("GET", "/placement")["rounds"]) == 1


# --- Lectures and rewards ---

def test_watching_a_lecture_earns_points_once(api, time):  # noqa: F811
    for _ in range(2):
        api("PUT", "/videos/abcdefghijk/watched")
    assert api("GET", "/videos/watched") == ["abcdefghijk"]
    api("DELETE", "/videos/abcdefghijk/watched")
    assert api("GET", "/videos/watched") == []
    api("PUT", "/videos/abcdefghijk/watched")
    assert api("GET", "/student/rewards")["points"] == 10
    api("PUT", "/videos/bad%20id/watched", expect=422)
    assert api("GET", "/student/activities")["items"][0]["activity_type"] == "video_watched"
    assert Api(api.client, BOB)("GET", "/student/rewards")["points"] == 0


def test_streaks_points_and_badges(api, time):  # noqa: F811
    topics = [{"title": f"T{i}"} for i in range(8)]
    subject = api("POST", "/subjects", {"name": "ML", "topics": topics})["id"]
    ids = [t["id"] for t in api("GET", f"/subjects/{subject}")["topics"]]
    for day in range(3):
        for value in (True, False, True):  # Ticking again earns nothing more.
            api("PATCH", f"/topics/{ids[day]}", {"is_completed": value})
        time.move(days=1)
    found = api("GET", "/student/rewards")
    assert (found["streak_days"], found["longest_streak"], found["active_today"], found["points"]) == (3, 3, False, 30)
    assert [d["active"] for d in found["week"]] == [False, False, False, True, True, True, False]
    assert {b["key"] for b in found["badges"] if b["earned"]} == {"first_step", "streak_3"}
    api("POST", "/notes", {"title": "N"})
    found = api("GET", "/student/rewards")
    assert found["today_points"] == 5 and not found["active_today"]  # A note earns points, but does not keep the streak.
    time.move(days=1)
    found = api("GET", "/student/rewards")
    assert (found["streak_days"], found["longest_streak"]) == (0, 3)
    for topic in ids[3:]:
        api("PATCH", f"/topics/{topic}", {"is_completed": True})
    api("PUT", "/videos/abcdefghijk/watched")
    assert api("GET", "/student/rewards")["today_points"] == 60


def test_points_of_one_type_are_capped_each_day(api, time):  # noqa: F811
    for i in range(9):
        api("POST", "/notes", {"title": f"N{i}"})
    assert api("GET", "/student/rewards")["points"] == 25


def test_streak_counting():
    from datetime import date
    days = {date(2027, 1, d) for d in (1, 2, 3, 6, 7)}
    assert streaks(days, date(2027, 1, 7)) == (2, 3) and streaks(days, date(2027, 1, 8)) == (2, 3) and streaks(days, date(2027, 1, 9)) == (0, 3)
    assert streaks(set(), date(2027, 1, 1)) == (0, 0)
