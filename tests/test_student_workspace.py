"""Student workspace: subjects, notes, goals, tasks, sessions, attempts, statistics, recommendations and privacy."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from backend.app.core import clock
from services.gemini_service import GeminiService
from tests.test_api import ALICE, BOB, auth, client, migrated_database, profiles  # noqa: F401 (fixtures)
from tests.test_api_study import gemini, library  # noqa: F401
from tests.test_coach import answer_key

NOON = datetime(2027, 3, 10, 12, tzinfo=timezone.utc)  # A Wednesday


class Api:
    def __init__(self, client, user=ALICE):  # noqa: F811
        self.client, self.user = client, user

    def __call__(self, method, path, body=None, expect=None):
        response = self.client.request(method, f"/api/v1{path}", json=body, headers=auth(self.user))
        assert response.status_code == expect if expect else response.is_success, response.text
        return response.json() if response.content else None


@pytest.fixture
def api(client):  # noqa: F811
    return Api(client)


@pytest.fixture
def time(monkeypatch):
    """A clock that moves only when a test moves it."""
    class Time:
        now = NOON

        def move(self, **amount):
            self.now += timedelta(**amount)

    time = Time()
    monkeypatch.setattr(clock, "now", lambda: time.now)
    return time


def study(api, time, minutes, **body):
    item = api("POST", "/study-sessions", {"planned_minutes": minutes, **body})
    time.move(minutes=minutes)
    return api("PATCH", f"/study-sessions/{item['id']}", {"action": "complete"})


def take(api, right, count=4, **body):
    """Take a new quiz and answer `right` questions correctly."""
    quiz = api("POST", "/quizzes", {"count": count, **body})
    attempt = api("POST", f"/assessments/{quiz['id']}/attempts")
    key = answer_key(api.client, quiz["id"])
    answers = [k if i < right else (k + 1) % 4 for i, k in enumerate(key)]
    return api("POST", f"/attempts/{attempt['attempt_id']}/submit", {"answers": answers})


# --- Access ---

ROUTES = [
    ("GET", "/student/dashboard"), ("GET", "/student/analytics"), ("GET", "/student/activities"), ("GET", "/student/preferences"), ("GET", "/subjects"),
    ("GET", "/notes"), ("GET", "/goals"), ("GET", "/study-tasks"), ("GET", "/study-sessions"), ("GET", "/study-sessions/open"), ("GET", "/assessments"),
    ("GET", "/attempts"), ("GET", "/recommendations"), ("GET", "/bookmarks"), ("POST", "/study/generate"),
]


@pytest.mark.parametrize("method, path", ROUTES)
def test_the_workspace_is_for_signed_in_students(client, profiles, method, path):  # noqa: F811
    assert client.request(method, f"/api/v1{path}", json={}).status_code == 401
    profiles[ALICE]["role"] = "Faculty"
    assert client.request(method, f"/api/v1{path}", json={}, headers=auth()).status_code == 403


def test_users_cannot_reach_each_others_items(library, time):  # noqa: F811
    alice, bob = Api(library), Api(library, BOB)
    when = NOON.isoformat()
    subject = alice("POST", "/subjects", {"name": "ML"})["id"]
    topic = alice("POST", f"/subjects/{subject}/topics", {"title": "T"})["id"]
    note = alice("POST", "/notes", {"title": "N", "content": "private"})["id"]
    goal = alice("POST", "/goals", {"title": "G", "goal_type": "skill", "target_value": 2})["id"]
    task = alice("POST", "/study-tasks", {"title": "T", "scheduled_at": when})["id"]
    session = alice("POST", "/study-sessions", {})["id"]
    bookmark = alice("POST", "/bookmarks", {"resource_type": "note", "resource_id": note})["id"]
    result = take(alice, 1)
    recommendation = alice("GET", "/recommendations")[0]["id"]
    for path, body in [
        (f"/subjects/{subject}", {"name": "x"}), (f"/topics/{topic}", {"title": "x"}), (f"/notes/{note}", {"title": "x"}), (f"/goals/{goal}", {"title": "x"}),
        (f"/study-tasks/{task}", {"title": "x"}), (f"/study-sessions/{session}", {"action": "discard"}), (f"/bookmarks/{bookmark}", {"annotation": "x"}),
        (f"/recommendations/{recommendation}", {"status": "dismissed"}),
    ]:
        bob("PATCH", path, body, expect=404)
        if not path.startswith(("/study-sessions", "/recommendations")):
            bob("DELETE", path, expect=404)
    for path in (f"/subjects/{subject}", f"/notes/{note}", f"/notes/{note}/export", f"/attempts/{result['attempt_id']}/results"):
        bob("GET", path, expect=404)
    bob("POST", f"/assessments/{result['id']}/attempts", expect=404)
    bob("POST", f"/attempts/{result['attempt_id']}/submit", {"answers": [0]}, expect=404)
    for kind, item, more in (("note", note, {}), ("question", result["id"], {"position": 0})):
        bob("POST", "/bookmarks", {"resource_type": kind, "resource_id": item, **more}, expect=404)
    for path, body in [
        ("/notes", {"title": "x"}), ("/goals", {"title": "x", "goal_type": "skill", "target_value": 1}), ("/study-sessions", {}), ("/quizzes", {}),
        ("/study-tasks", {"title": "x", "scheduled_at": when}), ("/study/generate", {"action": "summary"}),
    ]:
        bob("POST", path, {**body, "subject_id": subject}, expect=404)
    for path in ("/notes", "/goals", "/study-tasks", "/study-sessions", "/assessments", "/attempts", "/bookmarks", "/student/activities"):
        assert bob("GET", path)["total"] == 0
    assert bob("GET", "/subjects") == [] and bob("GET", "/recommendations") == [] and bob("GET", "/study-sessions/open") is None
    stats = bob("GET", "/student/dashboard")["stats"]
    assert not any(stats.values())


# --- Subjects ---

def test_subject_lifecycle(api):
    subject = api("POST", "/subjects", {"name": " Physics ", "priority": "high", "target_date": "2027-06-01"})
    assert subject["name"] == "Physics" and subject["accuracy"]["level"] == "not_tested"
    path = f"/subjects/{subject['id']}"
    topic = api("POST", f"{path}/topics", {"title": "Optics"})
    api("PATCH", f"/topics/{topic['id']}", {"is_completed": True})
    found = api("GET", path)
    assert (found["total_topics"], found["completed_topics"]) == (1, 1)
    assert found["topics"][0]["accuracy"]["percent"] is None  # Completing a topic is not evidence of knowing it.
    api("PATCH", path, {"status": "archived", "target_date": None})
    assert api("GET", "/subjects?status=active") == [] and api("GET", "/subjects?status=archived")[0]["target_date"] is None
    note = api("POST", "/notes", {"title": "N", "subject_id": subject["id"]})
    api("DELETE", path)
    assert api("GET", f"/notes/{note['id']}")["subject_id"] is None
    api("PATCH", f"/topics/{topic['id']}", {"title": "x"}, expect=404)
    api("POST", "/subjects", {"name": "  "}, expect=422)


def test_syllabus_topics_link_to_quiz_results(library):  # noqa: F811
    api = Api(library)
    syllabus = api("GET", "/documents?category=syllabus")[0]["id"]
    subject = api("POST", "/subjects", {"name": "ML"})["id"]
    added = api("POST", f"/subjects/{subject}/topics/import", {"document_id": syllabus})["added"]
    assert added > 3 and api("POST", f"/subjects/{subject}/topics/import", {"document_id": syllabus})["added"] == 0
    topic = next(t for t in api("GET", f"/subjects/{subject}")["topics"] if t["title"] == "Decision Trees")
    result = take(api, 3, topic=topic["evidence_key"])
    topic = next(t for t in api("GET", f"/subjects/{subject}")["topics"] if t["title"] == "Decision Trees")
    assert topic["accuracy"]["answered"] == result["total"] and topic["completed_at"] is None


def test_subject_topics_work_as_a_syllabus(library):  # noqa: F811
    """Topics from the engineering list link to past papers, quizzes and results without a syllabus file."""
    api = Api(library)
    topics = [{"title": "Clustering", "description": "Unit 1: Basics"}, {"title": "Surveying", "description": "Unit 1: Basics"}]
    subject = api("POST", "/subjects", {"name": "ML", "topics": topics})
    path = f"/analysis/evidence-map?subject_id={subject['id']}"
    assert subject["total_topics"] == 2 and not api("GET", path)["total_papers"]
    for document in api("GET", "/documents"):
        if document["category"] != "syllabus":
            api("PATCH", f"/documents/{document['id']}", {"subject_id": subject["id"]})
    found = {t["title"]: t for t in api("GET", path)["topics"]}
    assert set(found) == {"Clustering", "Surveying"} and found["Surveying"]["paper_count"] == 0
    assert found["Clustering"]["paper_count"] > 0 and found["Clustering"]["can_quiz"] and found["Clustering"]["unit"] == "Unit 1: Basics"

    saved = api("GET", f"/subjects/{subject['id']}")["topics"][0]
    api("PATCH", f"/topics/{saved['id']}", {"title": "Clustering methods"})
    result = take(api, 1, topic=found["Clustering"]["key"], subject_id=subject["id"])
    saved = api("GET", f"/subjects/{subject['id']}")["topics"][0]
    assert saved["title"] == "Clustering methods" and saved["accuracy"]["answered"] == result["total"]

    # The student's own syllabus replaces the built-in topics.
    syllabus = api("GET", "/documents?category=syllabus")[0]["id"]
    api("PATCH", f"/documents/{syllabus}", {"subject_id": subject["id"]})
    assert "Surveying" not in {t["title"] for t in api("GET", path)["topics"]}
    Api(library, BOB)("GET", path, expect=404)


def test_topics_with_a_subject_are_limited(api):
    api("POST", "/subjects", {"name": "X", "topics": [{"title": f"T{i}"} for i in range(81)]}, expect=422)
    api("POST", "/subjects", {"name": "X", "topics": [{"title": " "}]}, expect=422)
    assert api("GET", "/subjects") == []


# --- Notes ---

def test_answers_in_a_general_quiz_count_for_the_subject_of_their_document(library):  # noqa: F811
    api = Api(library)
    subject = api("POST", "/subjects", {"name": "ML"})["id"]
    for document in api("GET", "/documents"):
        api("PATCH", f"/documents/{document['id']}", {"subject_id": subject})
    result = take(api, 3)
    assert api("GET", f"/subjects/{subject}")["accuracy"]["answered"] == result["total"] > 0


def test_notes(api):
    first = api("POST", "/notes", {"title": "Entropy", "content": "**Disorder** <script>", "tags": ["a"]})
    second = api("POST", "/notes", {"title": "Trees", "origin": "ai", "sources": [{"filename": "a.pdf", "page": 2}]})
    titles = lambda query="": [n["title"] for n in api("GET", f"/notes?{query}")["items"]]  # noqa: E731
    assert titles() == ["Trees", "Entropy"] and titles("q=disorder") == titles("tag=a") == ["Entropy"] and titles("origin=ai") == ["Trees"]
    pinned = api("PATCH", f"/notes/{first['id']}", {"is_pinned": True})
    assert titles() == ["Entropy", "Trees"] and pinned["updated_at"] == first["updated_at"]
    assert api("PATCH", f"/notes/{first['id']}", {"content": "new"})["updated_at"] > first["updated_at"]
    export = lambda kind: api.client.get(f"/api/v1/notes/{second['id']}/export?format={kind}", headers=auth())  # noqa: E731
    assert "- a.pdf, page 2" in export("md").text and export("pdf").content.startswith(b"%PDF")
    api("PATCH", f"/notes/{second['id']}", {"title": "हिंदी"})
    assert export("pdf").json()["error"]["code"] == "pdf_characters" and export("md").status_code == 200
    api("DELETE", f"/notes/{first['id']}")
    assert titles() == ["हिंदी"]
    api("POST", "/notes", {"title": "x", "content": "x" * 100_001}, expect=422)


# --- Goals ---

def test_manual_goal_statuses(api, time):
    goal = api("POST", "/goals", {"title": "Learn", "goal_type": "skill", "target_value": 2, "deadline": "2027-03-12"})
    path = f"/goals/{goal['id']}"
    assert goal["status"] == "not_started" and goal["start_date"] == "2027-03-10"
    assert api("PATCH", path, {"current_value": 1})["status"] == "in_progress"
    time.move(days=3)
    assert api("GET", "/goals?status=overdue")["total"] == 1
    assert api("PATCH", path, {"deadline": "2027-03-20"})["status"] == "in_progress"
    for value in (2, 1, 2):
        goal = api("PATCH", path, {"current_value": value})
    assert goal["status"] == "completed"
    assert api("GET", "/student/activities?activity_type=goal_completed")["total"] == 1
    api("PATCH", path, {"deadline": "2027-01-01"}, expect=422)
    api("DELETE", path)


def test_automatic_goals_count_only_recorded_work(api, time):
    subject = api("POST", "/subjects", {"name": "ML"})["id"]
    daily = api("POST", "/goals", {"title": "Study", "goal_type": "daily", "metric": "study_minutes", "target_value": 30, "subject_id": subject})
    weekly = api("POST", "/goals", {"title": "Tasks", "goal_type": "weekly", "metric": "tasks_completed", "target_value": 1})
    assert (daily["deadline"], weekly["deadline"]) == ("2027-03-10", "2027-03-16")
    api("PATCH", f"/goals/{daily['id']}", {"current_value": 30}, expect=422)
    study(api, time, 20)  # Another subject
    study(api, time, 20, subject_id=subject)
    values = lambda: {g["title"]: (g["current_value"], g["status"]) for g in api("GET", "/goals")["items"]}  # noqa: E731
    assert values() == {"Study": (20, "in_progress"), "Tasks": (0, "not_started")}
    task = api("POST", "/study-tasks", {"title": "T", "scheduled_at": NOON.isoformat()})
    api("PATCH", f"/study-tasks/{task['id']}", {"is_completed": True})
    assert values()["Tasks"] == (1, "completed")
    api("PATCH", f"/study-tasks/{task['id']}", {"is_completed": False})
    assert values()["Tasks"] == (0, "not_started")
    time.move(days=1)
    study(api, time, 30, subject_id=subject)  # After the deadline
    assert values()["Study"] == (20, "overdue")


# --- Planner ---

def test_tasks(api, time):
    late = (NOON - timedelta(days=1)).isoformat()
    task = api("POST", "/study-tasks", {"title": "Read", "scheduled_at": late, "estimated_minutes": 45})
    api("POST", "/study-tasks", {"title": "Later", "scheduled_at": "2027-03-20T09:00:00+05:30"})
    titles = lambda query: [t["title"] for t in api("GET", f"/study-tasks?{query}")["items"]]  # noqa: E731
    assert titles("status=late") == ["Read"] and titles("status=open") == ["Read", "Later"]
    assert titles("start=2027-03-20T03:30:00Z&end=2027-03-20T03:31:00Z") == ["Later"]
    path = f"/study-tasks/{task['id']}"
    assert api("PATCH", path, {"scheduled_at": "2027-03-11T09:00:00Z"})["scheduled_at"] == "2027-03-11T09:00:00Z"
    assert titles("status=late") == []
    api("PATCH", path, {"is_completed": True})
    assert titles("status=completed") == ["Read"]
    api("POST", "/study-tasks", {"title": "x", "scheduled_at": "2027-03-11T09:00:00"}, expect=422)  # No time zone
    api("PATCH", path, {"deadline": "2027-03-01T09:00:00Z"}, expect=422)
    api("DELETE", path)
    assert titles("") == ["Later"]


# --- Focus sessions ---

def act(api, item, action, expect=None):
    return api("PATCH", f"/study-sessions/{item['id']}", {"action": action}, expect)


def test_pauses_do_not_count_as_study(api, time):
    item = api("POST", "/study-sessions", {"planned_minutes": 25})
    time.move(minutes=5)
    assert act(api, item, "pause")["active_seconds"] == 300
    time.move(hours=2)
    act(api, item, "pause")
    assert api("GET", "/study-sessions/open")["active_seconds"] == 300
    act(api, item, "resume")
    time.move(minutes=3)
    done = act(api, item, "complete")
    assert done["active_seconds"] == 480 and done["status"] == "completed"
    act(api, item, "resume", expect=409)


def test_a_forgotten_timer_counts_only_the_planned_time(api, time):
    item = api("POST", "/study-sessions", {"planned_minutes": 25})
    time.move(hours=9)
    done = act(api, item, "complete")
    assert done["active_seconds"] == 1500 and done["ended_at"] == "2027-03-10T12:25:00Z"


def test_one_open_session_and_no_empty_ones(api, time):
    item = api("POST", "/study-sessions", {})
    api("POST", "/study-sessions", {}, expect=409)
    time.move(seconds=30)
    act(api, item, "complete", expect=422)
    act(api, item, "discard")
    assert api("GET", "/study-sessions")["total"] == 0 and api("GET", "/study-sessions/open") is None
    api("POST", "/study-sessions", {})


# --- Assessments ---

def test_attempts_hide_answers_and_keep_every_result(library, time):  # noqa: F811
    api = Api(library)
    quiz = api("POST", "/quizzes", {"count": 4})
    attempt = api("POST", f"/assessments/{quiz['id']}/attempts", expect=201)
    assert set(attempt["questions"][0]) == {"topic_title", "question", "options"}
    assert api("POST", f"/assessments/{quiz['id']}/attempts")["attempt_id"] == attempt["attempt_id"]
    path = f"/attempts/{attempt['attempt_id']}"
    api("GET", f"{path}/results", expect=409)
    api("POST", "/bookmarks", {"resource_type": "question", "resource_id": quiz["id"], "position": 0}, expect=409)
    listed = str(api("GET", "/assessments")) + str(api("GET", "/attempts"))
    assert "explanation" not in listed and "answer'" not in listed
    time.move(seconds=90)
    key = answer_key(library, quiz["id"])
    result = api("POST", f"{path}/submit", {"answers": [key[0], (key[1] + 1) % 4, None, key[3]]})
    assert [result[k] for k in ("correct", "incorrect", "unanswered", "percent", "duration_seconds")] == [2, 1, 1, 50, 90]
    api("POST", f"{path}/submit", {"answers": key}, expect=409)
    assert api("GET", f"{path}/results") == result

    time.move(minutes=1)
    retry = api("POST", f"/assessments/{quiz['id']}/attempts")
    assert api("POST", f"/attempts/{retry['attempt_id']}/submit", {"answers": key})["percent"] == 100
    history = api("GET", "/attempts?status=submitted")
    assert [(a["percent"], a["is_retry"]) for a in history["items"]] == [(100, True), (50, False)]
    [summary] = api("GET", "/assessments")["items"]
    assert (summary["attempts"], summary["best_percent"], summary["in_progress"]) == (2, 100, False)
    # The retry repeats questions whose answers were shown, so it does not raise the measured level.
    assert api("GET", "/student/dashboard")["stats"]["average_score"] == 50
    assert sum(t["answered"] for t in api("GET", "/student/analytics")["topics"]) == 4


def test_a_quiz_can_use_one_subject_or_one_document(library):  # noqa: F811
    api = Api(library)
    empty = api("POST", "/subjects", {"name": "Empty"})["id"]
    api("POST", "/quizzes", {"subject_id": empty}, expect=422)
    notes = api("GET", "/documents?category=notes")[0]["id"]
    api("PATCH", f"/documents/{notes}", {"subject_id": empty})
    quiz = api("POST", "/quizzes", {"subject_id": empty, "count": 3})  # Notes alone are enough, without a syllabus.
    assert quiz["title"] == "Faculty_Notes_Machine_Learning.pdf"
    assert api("GET", f"/assessments?subject_id={empty}")["total"] == 1
    api("POST", "/quizzes", {"document_id": notes, "count": 3})


# --- Statistics ---

def test_dashboard_for_a_new_student(client, profiles, api):  # noqa: F811
    profiles[ALICE] |= {"full_name": "Asha Rao", "course": "B.Tech", "institution": None}
    found = api("GET", "/student/dashboard")
    assert found["profile"]["full_name"] == "Asha Rao" and found["profile"]["institution"] == ""
    assert found["stats"]["average_score"] is None and found["stats"]["study_minutes"] == 0
    assert not any(step["done"] for step in found["onboarding"]) and found["recommendation"] is None and len(found["week"]) == 7


def test_dashboard_counts_real_records(library, time):  # noqa: F811
    api = Api(library)
    api("PATCH", "/student/preferences", {"timezone": "Asia/Kolkata"})
    for _ in range(3):
        study(api, time, 30)
        time.move(days=1, minutes=-30)
    take(api, 2)
    api("POST", "/notes", {"title": "N"})
    api("POST", "/study-tasks", {"title": "T", "scheduled_at": (time.now + timedelta(days=1)).isoformat()})
    found = api("GET", "/student/dashboard")
    assert found["stats"] == {"study_minutes": 90, "documents": 5, "assessments_completed": 1, "average_score": 50, "goals_completed": 0,
                              "streak_days": 4, "notes": 1, "upcoming_tasks": 1}
    assert [d["minutes"] for d in found["week"]] == [0, 0, 0, 30, 30, 30, 0] and found["today"] == "2027-03-13"
    assert found["activities"][0]["activity_type"] == "note_saved"


def test_days_follow_the_students_time_zone(api, time):
    time.now = datetime(2027, 3, 10, 20, tzinfo=timezone.utc)
    study(api, time, 30)
    day = lambda: api("GET", "/student/analytics")["days"][0]["date"]  # noqa: E731
    assert day() == "2027-03-10"
    api("PATCH", "/student/preferences", {"timezone": "Asia/Kolkata"})
    assert day() == "2027-03-11"
    api("PATCH", "/student/preferences", {"timezone": "Mars/Base"}, expect=422)


def test_streak_ends_after_a_missed_day(api, time):
    streak = lambda: api("GET", "/student/analytics")["streak_days"]  # noqa: E731
    study(api, time, 10)
    time.move(days=1)
    assert streak() == 1
    time.move(days=1)
    assert streak() == 0


def test_analytics_need_enough_evidence(library, time):  # noqa: F811
    api = Api(library)
    topic = next(t for t in api("GET", "/analysis/evidence-map")["topics"] if t["title"] == "Decision Trees")["key"]
    for i in range(6):
        take(api, 2 if i < 3 else 4, topic=topic)
        time.move(minutes=5)
        found = api("GET", "/student/analytics")
        assert (found["improvement"] is None) == (i < 5) and found["attempts_needed"] == max(0, 5 - i)
    totals = [s["percent"] for s in found["scores"]]
    assert found["improvement"] == {"recent": round(sum(totals[3:]) / 3), "previous": round(sum(totals[:3]) / 3)}
    [row] = found["topics"]
    assert row["percent"] == round(100 * row["correct"] / row["answered"]) and len(found["weeks"]) == 12 and len(found["months"]) == 6


# --- Recommendations ---

def test_recommendation_rules(library, time):  # noqa: F811
    api = Api(library)
    kinds = lambda: {r["recommendation_type"]: r for r in api("GET", "/recommendations")}  # noqa: E731
    assert set(kinds()) == {"explore_document"}
    for document in api("GET", "/documents"):
        api("GET", f"/documents/{document['id']}")
    assert kinds() == {}

    syllabus = api("GET", "/documents?category=syllabus")[0]["id"]
    subject = api("POST", "/subjects", {"name": "ML"})["id"]
    api("POST", f"/subjects/{subject}/topics/import", {"document_id": syllabus})
    topic = next(t for t in api("GET", f"/subjects/{subject}")["topics"] if t["title"] == "Decision Trees")["evidence_key"]
    take(api, 0, topic=topic)
    weak = kinds()["targeted_revision"]
    assert weak["source"] == "rules" and weak["evidence"].startswith("0 of your last") and weak["priority"] == "high"
    for _ in range(4):
        take(api, 4, topic=topic)
    found = kinds()
    assert "targeted_revision" not in found and found["next_topic"]["subject_id"] == subject


def test_recommendations_can_be_accepted_dismissed_and_completed(library, time):  # noqa: F811
    api = Api(library)
    first, second, third = api("GET", "/recommendations")
    status = lambda item, value, expect=None: api("PATCH", f"/recommendations/{item['id']}", {"status": value}, expect)  # noqa: E731
    status(first, "accepted"), status(second, "dismissed"), status(third, "completed")
    status(second, "accepted", expect=409)
    assert api("GET", "/student/activities?activity_type=recommendation_accepted")["total"] == 1
    assert {first["id"]} <= {r["id"] for r in api("GET", "/recommendations")} and second["title"] not in str(api("GET", "/recommendations"))
    status(first, "completed")
    time.move(days=8)
    assert second["title"] in str(api("GET", "/recommendations"))


# --- Bookmarks ---

def test_bookmarks(library):  # noqa: F811
    api = Api(library)
    result = take(api, 1)
    body = {"resource_type": "mistake", "resource_id": result["id"], "position": 1}
    mistake = api("POST", "/bookmarks", body)
    assert mistake["title"] == result["questions"][1]["question"][:300] and mistake["attempt_id"] == result["attempt_id"]
    assert api("POST", "/bookmarks", body)["id"] == mistake["id"]
    note = api("POST", "/notes", {"title": "Old name"})["id"]
    api("POST", "/bookmarks", {"resource_type": "note", "resource_id": note})
    api("PATCH", f"/notes/{note}", {"title": "New name"})
    api("POST", "/bookmarks", {"resource_type": "question", "title": "Define entropy", "content": "Define entropy."})
    assert [b["title"] for b in api("GET", "/bookmarks?resource_type=note")["items"]] == ["New name"]
    api("PATCH", f"/bookmarks/{mistake['id']}", {"annotation": "check the formula"})
    assert api("GET", "/bookmarks?q=formula")["total"] == 1
    api("DELETE", f"/notes/{note}")
    api("DELETE", f"/bookmarks/{mistake['id']}")
    assert [b["title"] for b in api("GET", "/bookmarks")["items"]] == ["Define entropy"]
    for bad in ({"resource_type": "note"}, {"resource_type": "question", "resource_id": str(uuid4())}, {"resource_type": "concept", "title": "x"}):
        api("POST", "/bookmarks", bad, expect=422)


# --- AI workspace ---

def test_answers_cite_only_real_passages(library, gemini):  # noqa: F811
    api = Api(library)
    gemini["text"] = "SUPPORTED\nK-Means groups points [1]. Also [99]."
    found = api("POST", "/study/generate", {"action": "ask", "request": "What is K-Means?"})
    assert found["support"] == "supported" and found["text"].startswith("K-Means") and [s["number"] for s in found["sources"]] == [1]
    assert found["sources"][0]["page"] >= 1 and "K-Means" in gemini["prompts"][0]
    gemini["text"] = "NOT_SUPPORTED\nYour files do not mention Rome."
    assert api("POST", "/study/generate", {"action": "ask", "request": "Who ruled Rome?"})["support"] == "not_supported"
    gemini["text"] = "SUPPORTED\nNo sources here."
    notes = api("POST", "/study/generate", {"action": "concise_notes"})
    assert notes["support"] == "partly"  # A claim without a source is not shown as supported.
    assert api("GET", "/student/activities?activity_type=notes_generated")["total"] == 1
    gemini["error"] = True
    api("POST", "/study/generate", {"action": "summary"}, expect=502)


def test_without_gemini_only_honest_results_are_given(library, monkeypatch):  # noqa: F811
    monkeypatch.setattr(GeminiService, "is_connected", False)
    api = Api(library)
    found = api("POST", "/study/generate", {"action": "ask", "request": "What is K-Means?"})
    assert found["mode"] == "search" and "not an answer" in found["text"] and any("K-Means" in s["excerpt"] for s in found["sources"])
    assert api("POST", "/study/generate", {"action": "ask", "request": "Who ruled ancient Rome?"})["support"] == "not_supported"
    assert "asked in 3 of 3 papers" in api("POST", "/study/generate", {"action": "exam_questions"})["text"]
    api("POST", "/study/generate", {"action": "summary"}, expect=503)
    api("POST", "/study/generate", {"action": "ask"}, expect=422)


def test_without_documents_gemini_answers_from_general_knowledge(api, gemini, monkeypatch):  # noqa: F811
    gemini["text"] = "Paging splits memory into frames."
    subject = api("POST", "/subjects", {"name": "Operating System"})["id"]
    found = api("POST", "/study/generate", {"action": "ask", "request": "What is paging?", "subject_id": subject})
    assert (found["mode"], found["support"], found["sources"], found["subject_id"]) == ("gemini", "general", [], subject)
    assert "Operating System" in gemini["prompts"][0] and "PASSAGES" not in gemini["prompts"][0]
    api("POST", "/study/generate", {"action": "summary"}, expect=422)  # Nothing says what to summarise.
    for action in ("summary", "concise_notes", "explanation", "exam_questions"):
        assert api("POST", "/study/generate", {"action": action, "request": "Deadlocks"})["support"] == "general"
    assert api("GET", "/student/activities?activity_type=notes_generated")["total"] == 0
    monkeypatch.setattr(GeminiService, "is_connected", False)
    api("POST", "/study/generate", {"action": "ask", "request": "What is paging?"}, expect=503)


def test_general_knowledge_is_used_only_when_asked_or_needed(library, gemini):  # noqa: F811
    api = Api(library)
    gemini["text"] = "SUPPORTED\nK-Means [1]."
    assert api("POST", "/study/generate", {"action": "ask", "request": "What is K-Means?"})["support"] == "supported"
    gemini["text"] = "Rome had emperors."
    assert api("POST", "/study/generate", {"action": "ask", "request": "Who ruled Rome?", "use_documents": False})["support"] == "general"
    empty = api("POST", "/subjects", {"name": "History"})["id"]
    assert api("POST", "/study/generate", {"action": "ask", "request": "Who ruled Rome?", "subject_id": empty})["support"] == "general"
    Api(library, BOB)("POST", "/study/generate", {"action": "ask", "request": "Who ruled Rome?", "subject_id": empty}, expect=404)
    missing = api("GET", "/documents")[0]["id"]
    Api(library, BOB)("POST", "/study/generate", {"action": "ask", "request": "Who ruled Rome?", "document_id": missing}, expect=404)


def test_ai_requests_are_limited_for_each_user(library, gemini):  # noqa: F811
    library.app.state.settings.gemini_api_key = "key"
    library.app.state.ai_limiter.limit = 2
    alice, bob = Api(library), Api(library, BOB)
    gemini["text"] = "PARTLY\nx"
    for _ in range(2):
        alice("POST", "/study/generate", {"action": "summary"})
    alice("POST", "/answers", {"question": "Explain K-Means"}, expect=429)
    bob("POST", "/answers", {"question": "Explain K-Means"})


def test_sign_in_settings_never_include_a_secret_key(client):  # noqa: F811
    import jwt

    settings = client.app.state.settings
    read = lambda key: (setattr(settings, "supabase_key", key), client.get("/api/v1/auth/config").json())[1]  # noqa: E731
    assert read("sb_publishable_x")["key"] == "sb_publishable_x" and read(jwt.encode({"role": "anon"}, "k" * 32))["url"]
    assert read("sb_secret_x") is None and read(jwt.encode({"role": "service_role"}, "k" * 32)) is None
