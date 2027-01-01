"""Baseline for the agent: its tools, the offline mode, and the Gemini tool-calling loop."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from services import agent_service
from services.agent_service import _execute_tool, run_exam_agent


class Step(SimpleNamespace):
    def model_dump(self):
        return dict(vars(self))


def scripted_gemini(monkeypatch, turns):
    """Replace only the Gemini network client. The loop and the tools under test are real."""
    requests = []

    def create(**kwargs):
        requests.append({**kwargs, "input": list(kwargs["input"])})
        turn = turns[min(len(requests), len(turns)) - 1]
        if isinstance(turn, Exception):
            raise turn
        return turn

    client = SimpleNamespace(interactions=SimpleNamespace(create=create))
    monkeypatch.setattr(
        agent_service, "GeminiService", lambda key: SimpleNamespace(is_connected=True, _client=client)
    )
    return requests


def call(name, arguments):
    return SimpleNamespace(
        steps=[Step(type="function_call", name=name, arguments=arguments, id="c1")], output_text=""
    )


def test_list_and_search_tools(documents):
    listed = _execute_tool("list_uploaded_documents", {}, documents, {})
    assert listed["total_files"] == 5
    found = _execute_tool("search_study_materials", {"keyword": "k-means"}, documents, {})
    assert found["matches"] and all("k-means" in m["text"].lower() for m in found["matches"])
    assert "error" in _execute_tool("search_study_materials", {"keyword": ""}, documents, {})
    assert "error" in _execute_tool("no_such_tool", {}, documents, {})


def test_offline_agent_builds_a_plan(documents):
    result = run_exam_agent("Find repeated PYQs and build a 5-day study plan", "", documents)
    assert result["mode"] == "local"
    assert [s["tool"] for s in result["trace"]] == [
        "list_uploaded_documents", "analyze_pyq_papers", "create_study_schedule",
    ]
    plan = result["state_updates"]["study_plan"]
    assert len(plan["schedule"]) == 5
    assert plan["pdf_bytes"].startswith(b"%PDF") and plan["img_bytes"].startswith(b"\x89PNG")


def test_offline_agent_with_no_files_stops_early():
    result = run_exam_agent("build a plan", "", {"Syllabus": {}, "PYQ Papers": {}, "Faculty Notes": {}})
    assert len(result["trace"]) == 1 and "0 uploaded files" in result["final_text"]


def test_gemini_loop_runs_the_tool_and_returns_its_result(monkeypatch, documents):
    done = SimpleNamespace(steps=[Step(type="model_output")], output_text="All done")
    requests = scripted_gemini(monkeypatch, [call("analyze_pyq_papers", {"min_frequency": 2}), done])
    result = run_exam_agent("find repeats", "key", documents)
    assert result["mode"] == "gemini" and result["final_text"] == "All done"
    assert result["trace"][0]["result"]["total_papers"] == 3
    reply = requests[1]["input"][-1]
    assert reply["type"] == "function_result" and reply["call_id"] == "c1"


def test_gemini_loop_stops_at_the_step_limit(monkeypatch, documents):
    requests = scripted_gemini(monkeypatch, [call("list_uploaded_documents", {})])
    result = run_exam_agent("loop", "key", documents, max_steps=3)
    assert len(requests) == 3 and "maximum" in result["final_text"]


def test_gemini_failure_is_reported(monkeypatch, documents):
    scripted_gemini(monkeypatch, [RuntimeError("quota")])
    assert "quota" in run_exam_agent("goal", "key", documents)["error"]


def finished(text="Done"):
    return SimpleNamespace(steps=[Step(type="model_output")], output_text=text)


def plan_arguments(**changes):
    exam = date.today() + timedelta(days=2)
    item = {"day": 1, "date": date.today().isoformat(), "subject": "ML", "hours": 2, "focus": "K-Means"}
    return {"exam_date": exam.isoformat(), "subjects": ["ML"], "plan_summary": "Study.", "schedule": [item], **changes}


def test_search_gives_the_page_and_falls_back_to_key_terms(documents):
    found = _execute_tool("search_study_materials", {"keyword": "k-means"}, documents, {})["matches"]
    assert all(m["page"] >= 1 and "context" in m for m in found)
    assert _execute_tool("search_study_materials", {"keyword": "explain K-Means"}, documents, {})["matches"]


def test_topics_are_ranked_by_past_papers(documents):
    result = _execute_tool("rank_syllabus_topics", {}, documents, {})
    asked = [t["papers_asking"] for t in result["topics"]]
    assert asked[0] >= 1 and asked == sorted(asked, reverse=True)
    assert "error" in _execute_tool("rank_syllabus_topics", {}, {}, {})


def test_quiz_comes_from_the_notes(documents):
    updates = {}
    result = _execute_tool("create_practice_quiz", {"count": 3}, documents, updates)
    assert len(result["questions"]) == len(updates["practice_quiz"]) == 3
    assert all(q["answer"] in q["options"] for q in result["questions"])
    assert "error" in _execute_tool("create_practice_quiz", {"topic": "Ancient Rome"}, documents, {})


@pytest.mark.parametrize("changes", [
    {"exam_date": "next Friday"}, {"exam_date": "2020-01-01"}, {"schedule": []}, {"schedule": [{"day": 1}]},
    {"schedule": [{"day": 1, "date": "2020-01-01", "subject": "ML", "hours": 2, "focus": "x"}]},
])
def test_wrong_schedules_are_refused(documents, changes):
    updates = {}
    assert "error" in _execute_tool("create_study_schedule", plan_arguments(**changes), documents, updates)
    assert updates == {}


def test_agent_can_correct_a_refused_schedule(monkeypatch, documents):
    bad, good = plan_arguments(exam_date="soon"), plan_arguments()
    requests = scripted_gemini(monkeypatch, [call("create_study_schedule", bad), call("create_study_schedule", good), finished()])
    seen = []
    result = run_exam_agent("plan", "key", documents, on_step=seen.append)
    assert requests[1]["input"][-1]["is_error"] is True and requests[2]["input"][-1]["is_error"] is False
    assert result["state_updates"]["study_plan"]["pdf_bytes"] and seen == result["trace"] and len(seen) == 2


def test_follow_up_sends_the_earlier_conversation(monkeypatch, documents):
    requests = scripted_gemini(monkeypatch, [finished()])
    run_exam_agent("make it shorter", "key", documents, previous=[{"goal": "explain PCA", "answer": "PCA is..."}])
    assert [s["type"] for s in requests[0]["input"]] == ["user_input", "model_output", "user_input"]


def test_a_working_model_is_kept_and_the_last_step_has_no_tools(monkeypatch, documents):
    requests = scripted_gemini(monkeypatch, [RuntimeError("busy"), call("list_uploaded_documents", {}), finished()])
    result = run_exam_agent("list", "key", documents, max_steps=2)
    assert result["final_text"] == "Done"
    assert requests[0]["model"] != requests[1]["model"] == requests[2]["model"]
    assert "generation_config" not in requests[1] and requests[2]["generation_config"] == {"tool_choice": "none"}


def test_an_empty_reply_is_an_error(monkeypatch, documents):
    scripted_gemini(monkeypatch, [finished("")])
    assert "empty" in run_exam_agent("goal", "key", documents)["error"]


def test_agent_page_shows_a_quiz_and_remembers_the_conversation(monkeypatch, documents, open_page):
    requests = scripted_gemini(monkeypatch, [call("create_practice_quiz", {"count": 2}), finished("Here is your quiz")])
    app = open_page("AI Agent", documents=documents)
    app.text_area[0].set_value("quiz me").run()
    next(b for b in app.button if b.label == "Start AI Agent").click().run()
    assert not app.exception and len(requests) == 2
    assert sum(e.label == "Show answer" for e in app.expander) == 2
    assert app.session_state["agent_conversation"] == [{"goal": "quiz me", "answer": "Here is your quiz"}]
    next(b for b in app.button if b.label == "New conversation").click().run()
    assert app.session_state["agent_conversation"] == []
