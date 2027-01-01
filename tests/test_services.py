"""Baseline for parsing, question analysis and exports."""

from datetime import datetime

from services.pyq_engine import normalize_question, parse_questions_from_text, run_pyq_analysis
from services.report_generator import generate_answer_pdf, generate_plan_pdf
from services.visualizer import generate_schedule_image


def test_sample_pdfs_contain_text(documents):
    docs = [doc for group in documents.values() for doc in group.values()]
    assert len(docs) == 5
    assert all(doc["pages"] >= 1 and len(doc["text"]) > 200 for doc in docs)


def test_normalize_ignores_numbering_case_and_punctuation():
    assert normalize_question("Q1. Explain K-Means!") == normalize_question("3) explain kmeans")


def test_parser_keeps_questions_and_skips_headers():
    text = "Time: 3 Hours maximum\nQ1. Explain supervised learning in detail.\nQ2. Define entropy and information gain."
    assert parse_questions_from_text(text) == [
        "Q1. Explain supervised learning in detail.",
        "Q2. Define entropy and information gain.",
    ]


def test_repeated_questions_are_ranked_first():
    docs = {
        "A": {"text": "Q1. Explain supervised learning.\nQ2. Define entropy in detail.", "pages": 1},
        "B": {"text": "Q5. Explain supervised learning!", "pages": 1},
    }
    results = run_pyq_analysis(docs)
    assert results[0]["normalized"] == "explain supervised learning"
    assert results[0]["frequency"] == 2
    assert sorted(results[0]["appeared_in"]) == ["A", "B"]


def test_sample_papers_give_six_questions_each(documents):
    for paper in documents["PYQ Papers"].values():
        assert len(parse_questions_from_text(paper["text"])) == 6


def test_exports_create_real_files():
    schedule = [{"day": 1, "date": "01 Jan", "subject": "ML", "hours": 3, "focus": "K-Means"}]
    assert generate_answer_pdf("What is ML?", "## Idea\n- **Learning** from data", "5", "ML").startswith(b"%PDF")
    assert generate_plan_pdf("# Plan\nStudy", ["ML"], datetime(2027, 2, 1), 30).startswith(b"%PDF")
    assert generate_schedule_image(schedule, "01 February 2027").startswith(b"\x89PNG")
    assert generate_schedule_image([]) is None
