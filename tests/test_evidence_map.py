"""The evidence map, question matching and their measured quality."""

import pytest

from services.evidence_map import build_evidence_map, read_topics
from services.pyq_engine import run_pyq_analysis
from tests.evaluate_matching import evaluate
from tests.test_api import BOB, auth, client, migrated_database, profiles  # noqa: F401 (fixtures)
from tests.test_api_study import library  # noqa: F401


def doc(text):
    return {"d": {"text": text}}


@pytest.fixture
def sample_map(documents):
    return build_evidence_map(documents["Syllabus"], documents["PYQ Papers"], documents["Faculty Notes"])


def topic(result, start):
    return next(t for t in result["topics"] if t["title"].startswith(start))


def test_sample_topics_link_to_checkable_evidence(sample_map):
    clustering = topic(sample_map, "Clustering")
    assert (clustering["paper_count"], clustering["notes_status"], clustering["priority"]) == (3, "covered", "study_first")
    assert all("K-Means" in q["question"] and q["page"] == 1 for q in clustering["questions"])
    assert clustering["notes"][0]["heading"].startswith("Module 4")


def test_missing_notes_and_unasked_topics_are_reported(sample_map):
    assert topic(sample_map, "Evaluation Metrics")["priority"] == "find_notes"
    assert topic(sample_map, "Dimensionality")["notes_status"] == "mentioned"
    assert topic(sample_map, "Logistic")["priority"] == "not_asked"


def test_no_question_is_lost(sample_map):
    linked = sum(len(t["questions"]) for t in sample_map["topics"])
    assert linked + len(sample_map["unmatched_questions"]) == 18


def test_evidence_keeps_its_page_number():
    text = "\n--- Page 1 ---\nQ1. Explain paging in detail.\n--- Page 2 ---\nQ2. Explain deadlocks in detail."
    result = build_evidence_map(doc("Unit 1: Deadlocks\nUnit 2: Paging"), doc(text), {})
    assert topic(result, "Deadlocks")["questions"][0]["page"] == 2


@pytest.mark.parametrize("text, titles", [
    ("UNIT I - Trees: Traversal. \nUNIT II: Graphs", ["Trees: Traversal.", "Graphs"]),
    ("Unit 1: Basics\n- Arrays: one and two dimensional\n- Linked lists\nReferences\n- A Book", ["Arrays", "Linked lists"]),
    ("• Sorting: quick sort\n• Searching: binary search", ["Sorting", "Searching"]),
    ("Welcome to the course. No topics are listed.", []),
])
def test_common_syllabus_formats(text, titles):
    assert [t.title for t in read_topics(doc(text))] == titles


def test_empty_library_gives_an_empty_map():
    assert build_evidence_map({}, {}, {}) == {"topics": [], "unmatched_questions": []}
    assert len(build_evidence_map({}, doc("Q1. Explain paging in detail."), {})["unmatched_questions"]) == 1


def test_question_numbers_do_not_make_questions_similar():
    papers = {"a": {"text": "Q1. Explain the Banker's algorithm."}, "b": {"text": "Q1. What is a hypervisor in computing?"}}
    assert [r["frequency"] for r in run_pyq_analysis(papers)] == [1, 1]


def test_two_questions_in_one_paper_stay_separate():
    text = "Q1. Explain K-Means clustering.\nQ2. Describe the K-Means clustering algorithm."
    assert [r["frequency"] for r in run_pyq_analysis(doc(text))] == [1, 1]


def test_matching_quality_does_not_drop():
    """The measured result is in docs/MATCHING_EVALUATION.md. Raise these numbers when it improves."""
    result = evaluate()
    assert result["topic_correct"] >= 42 and result["pairs_correct"] >= 10 and result["pairs_joined"] <= 10


def test_api_map_and_wordings(library):  # noqa: F811
    result = library.get("/api/v1/analysis/evidence-map", headers=auth()).json()
    assert (result["total_syllabi"], result["total_papers"], result["total_notes"]) == (1, 3, 1)
    assert topic(result, "Clustering")["questions"][0]["document"]["filename"].startswith("PYQ_Paper")
    questions = library.get("/api/v1/analysis/questions?min_papers=3", headers=auth()).json()["questions"]
    assert len(questions) == 2 and all(len(q["wordings"]) == 3 for q in questions)


def test_api_map_is_private(library):  # noqa: F811
    assert library.get("/api/v1/analysis/evidence-map").status_code == 401
    other = library.get("/api/v1/analysis/evidence-map", headers=auth(BOB)).json()
    assert other["topics"] == [] and other["total_papers"] == 0


def test_a_short_saved_topic_is_found_when_another_topic_shares_its_word():
    from services.evidence_map import build_evidence_map, saved_topic

    saved = [saved_topic(title, "Unit 3: Memory", title.lower()) for title in ("Page replacement algorithms", "Paging", "Segmentation")]
    paper = "Q1. Explain paging with a diagram.\nQ2. Compare page replacement algorithms with examples.\nQ3. Describe the French Revolution.\n"
    found = build_evidence_map({}, {"p": {"text": paper}}, {}, saved=saved)
    counts = {t["title"]: len(t["questions"]) for t in found["topics"]}
    assert counts == {"Paging": 1, "Page replacement algorithms": 1, "Segmentation": 0} and len(found["unmatched_questions"]) == 1
