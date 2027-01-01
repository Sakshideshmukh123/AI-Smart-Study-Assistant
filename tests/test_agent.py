"""Baseline for the agent: its tools, the offline mode, and the Gemini tool-calling loop."""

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
