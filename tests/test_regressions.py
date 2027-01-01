"""Regression tests for bugs found in the first code review (B1 to B9)."""

from types import SimpleNamespace

import pytest

from services.pyq_engine import run_pyq_analysis
from services.agent_service import run_exam_agent
from services.gemini_service import GeminiError, GeminiService
from services.report_generator import generate_answer_pdf



def test_question_from_pyq_survives_a_rerun(open_page):
    app = open_page("Answers", target_question="Explain K-Means clustering.")
    assert app.text_area[0].value == "Explain K-Means clustering."
    next(b for b in app.button if b.label == "Generate Model Answer").click().run()
    assert app.text_area[0].value == "Explain K-Means clustering."


def test_rerun_keeps_mastered_questions(open_page):
    alpha, beta = "Q1. Explain alpha particles fully.", "Q2. Explain beta decay in detail."
    papers = {"A": {"text": f"{alpha}\n{beta}", "pages": 1}, "B": {"text": alpha, "pages": 1}}
    app = open_page("PYQ Trends", documents={"Syllabus": {}, "PYQ Papers": papers, "Faculty Notes": {}})
    app.checkbox[0].check().run()
    assert app.session_state["mastered_questions"] == {alpha}, "test setup"
    for name in ("C", "D"):
        app.session_state["documents"]["PYQ Papers"][name] = {"text": beta, "pages": 1}
    next(b for b in app.button if b.label == "Re-run Analysis").click().run()
    assert app.session_state["mastered_questions"] == {alpha}


def test_pdf_export_accepts_angle_brackets():
    assert generate_answer_pdf("Compare", "Use the rule if x <b and y > c", "5").startswith(b"%PDF")


def test_gemini_errors_are_not_answers():
    service = GeminiService("")

    def fail(**kwargs):
        raise RuntimeError("quota exceeded")

    service._client = SimpleNamespace(interactions=SimpleNamespace(create=fail))
    with pytest.raises(GeminiError, match="quota exceeded"):
        service.ask("question")


def test_answer_context_includes_faculty_notes(monkeypatch, documents):
    from views import answer_view

    monkeypatch.setattr(answer_view.st, "session_state", SimpleNamespace(documents=documents))
    assert "Faculty Notes:" in answer_view._get_context_summary()


def test_new_paper_updates_analysis(open_page, documents):
    app = open_page("PYQ Trends", documents=documents)
    app.session_state["documents"]["PYQ Papers"]["New.pdf"] = {"text": "Q1. Explain quantum annealing hardware.", "pages": 1}
    app.run()
    assert any("quantum" in r["question"] for r in app.session_state["pyq_results"])


def test_agent_survives_a_tool_error(monkeypatch, documents):
    from tests.test_agent import call, scripted_gemini, Step

    done = SimpleNamespace(steps=[Step(type="model_output")], output_text="done")
    scripted_gemini(monkeypatch, [call("analyze_pyq_papers", {"min_frequency": "two"}), done])
    assert run_exam_agent("goal", "key", documents)["final_text"] == "done"


def test_planner_topics_come_from_the_syllabus(open_page):
    history = {"Syllabus": {"h.pdf": {"text": "Unit 1: Ancient Rome", "pages": 1}}, "PYQ Papers": {}, "Faculty Notes": {}}
    assert "Machine Learning" not in open_page("Planner", documents=history).text_area[0].value


def test_gemini_error_is_shown_and_not_saved(open_page, monkeypatch):
    def fail(self, prompt, system=""):
        raise GeminiError("quota exceeded")

    monkeypatch.setattr(GeminiService, "is_connected", True)
    monkeypatch.setattr(GeminiService, "ask", fail)
    app = open_page("Answers", target_question="Explain K-Means.")
    next(b for b in app.button if b.label == "Generate Model Answer").click().run()
    assert [e.value for e in app.error] == ["quota exceeded"]
    assert app.session_state["generated_answers"] == {}


def test_long_files_share_the_context_limit(monkeypatch):
    from views import answer_view

    docs = {"Syllabus": {"s": {"text": "S" * 100}}, "PYQ Papers": {"p": {"text": "P" * 9000}}, "Faculty Notes": {"n": {"text": "N" * 9000}}}
    monkeypatch.setattr(answer_view.st, "session_state", SimpleNamespace(documents=docs))
    context = answer_view._get_context_summary(1000)
    assert context.count("S" * 100) == 1 and context.count("PP") > 200 and context.count("NN") > 200


def test_scanned_pdf_is_detected():
    from services.pdf_parser import contains_text

    assert not contains_text("\n--- Page 1 ---\n\n--- Page 2 ---\n ")
    assert contains_text("\n--- Page 1 ---\nUnit 1")


def test_reworded_questions_are_matched(documents):
    """B9: the sample papers ask about K-Means three times, each time in other words."""
    k_means = next(r for r in run_pyq_analysis(documents["PYQ Papers"]) if "K-Means" in r["question"])
    assert k_means["frequency"] == 3
    assert len({w["question"] for w in k_means["wordings"]}) == 3
