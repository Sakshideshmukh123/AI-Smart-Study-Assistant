"""API tests for the study tools and the development preview mode."""

import base64
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from services.gemini_service import GeminiError, GeminiService
from tests.conftest import ROOT, SAMPLES
from tests.test_api import ALICE, BOB, URL, auth, client, migrated_database, profiles  # noqa: F401 (fixtures)

CATEGORIES = {"Syllabus": "syllabus", "PYQ Papers": "pyq", "Faculty Notes": "notes"}


@pytest.fixture
def library(client):  # noqa: F811
    for shelf, names in SAMPLES.items():
        for name in names:
            response = client.post("/api/v1/documents", headers=auth(), data={"category": CATEGORIES[shelf]},
                                   files={"file": (name, (ROOT / "sample_data" / name).read_bytes())})
            assert response.status_code == 201
    return client


@pytest.fixture
def gemini(client, monkeypatch):  # noqa: F811
    """Replace only the Gemini call and record what would be sent."""
    prompts = []

    def ask(self, prompt, system=""):
        prompts.append(prompt)
        if gemini_reply["error"]:
            raise GeminiError("quota exceeded")
        return gemini_reply["text"]

    gemini_reply = {"text": "## Answer\nUse x <b.", "error": False, "prompts": prompts}
    monkeypatch.setattr(GeminiService, "is_connected", True)
    monkeypatch.setattr(GeminiService, "ask", ask)
    return gemini_reply


def post(client, path, body, user=ALICE):  # noqa: F811
    return client.post(f"/api/v1{path}", json=body, headers=auth(user))


def test_agent_runs_real_tools_on_saved_documents(library):
    result = post(library, "/agent/runs", {"goal": "Find repeated questions and build a 5-day plan"}).json()
    assert result["mode"] == "local"
    assert [s["tool"] for s in result["steps"]] == ["list_uploaded_documents", "analyze_pyq_papers", "create_study_schedule"]
    assert all(s["ok"] for s in result["steps"])
    files = {d["filename"]: base64.b64decode(d["data"]) for d in result["downloads"]}
    assert files["study-plan.pdf"].startswith(b"%PDF") and files["timetable.png"].startswith(b"\x89PNG")


def test_agent_reports_the_passages_it_found(library):
    result = post(library, "/agent/runs", {"goal": "Search my notes for K-Means"}).json()
    assert result["sources"] and all("k-means" in s["excerpt"].lower() for s in result["sources"])


def test_agent_sees_only_the_callers_documents(library):
    result = post(library, "/agent/runs", {"goal": "build a plan"}, user=BOB).json()
    assert "0 uploaded files" in result["text"]


def test_answer_uses_every_document(library, gemini):
    result = post(library, "/answers", {"question": "Explain K-Means", "marks": 10}).json()
    assert len(result["sources"]) == 5 and "Faculty Notes:" in gemini["prompts"][0]
    assert base64.b64decode(result["downloads"][0]["data"]).startswith(b"%PDF")


def test_ai_tools_explain_a_missing_key(client):  # noqa: F811
    response = post(client, "/answers", {"question": "Explain K-Means"})
    assert response.status_code == 503 and response.json()["error"]["code"] == "ai_not_configured"


def test_ai_failures_are_errors(client, gemini):  # noqa: F811
    gemini["error"] = True
    response = post(client, "/answers", {"question": "Explain K-Means"})
    assert response.status_code == 502 and "quota exceeded" in response.json()["error"]["message"]


def test_study_plan(library, gemini):
    gemini["text"] = '# Plan\n```json\n{"schedule": [{"day": 1, "date": "D1", "subject": "ML", "hours": 2, "focus": "x"}]}\n```'
    body = {"exam_date": str(date.today() + timedelta(days=9)), "daily_hours": 3, "subjects": ["ML"]}
    result = post(library, "/study-plans", body).json()
    assert result["text"] == "# Plan" and len(result["downloads"]) == 2 and "In 9 days" in gemini["prompts"][0]
    gemini["text"] = '# Plan\n```json\n{"schedule": ["wrong shape"]}\n```'
    assert len(post(library, "/study-plans", body).json()["downloads"]) == 1
    assert post(library, "/study-plans", {**body, "exam_date": "2020-01-01"}).status_code == 422


def test_blueprint_without_ai(library):
    result = post(library, "/blueprints", {"subject": "Machine Learning", "total_marks": 50}).json()
    assert result["mode"] == "template" and result["topics"] and "Total Marks:** 50" in result["text"]


@pytest.mark.parametrize("path", ["/answers", "/agent/runs", "/study-plans", "/blueprints"])
def test_study_tools_need_sign_in(client, path):  # noqa: F811
    body = {"question": "abc", "goal": "abc", "subject": "abc", "subjects": ["a"], "daily_hours": 1,
            "exam_date": str(date.today() + timedelta(days=9))}
    assert client.post(f"/api/v1{path}", json=body).status_code == 401


def preview_app(tmp_path, **changes):
    return create_app(Settings(**{"supabase_url": URL, "supabase_key": "k", "gemini_api_key": "", "dev_preview": True,
                                  "database_url": f"sqlite:///{tmp_path / 'p.db'}", **changes}))


def test_preview_mode_works_only_from_this_computer(tmp_path):
    with TestClient(preview_app(tmp_path), client=("127.0.0.1", 1)) as local:
        assert local.get("/api/v1/me").json()["role"] == "Preview"
        assert local.get("/api/v1/status").json() == {"ai_configured": False, "dev_preview": True}
    with TestClient(preview_app(tmp_path), client=("192.168.1.20", 1)) as remote:
        assert remote.get("/api/v1/me").status_code == 401


def test_preview_mode_is_off_by_default_and_refuses_a_shared_database(tmp_path):
    with TestClient(preview_app(tmp_path, dev_preview=False), client=("127.0.0.1", 1)) as local:
        assert local.get("/api/v1/me").status_code == 401
    with pytest.raises(RuntimeError):
        preview_app(tmp_path, database_url="postgresql://u:p@localhost/db")
