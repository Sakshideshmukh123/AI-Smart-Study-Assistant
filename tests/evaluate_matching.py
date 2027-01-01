"""Measure how well questions are matched. Run: python -m tests.evaluate_matching"""

import json
from itertools import combinations
from pathlib import Path

from services.evidence_map import _Matcher, read_topics
from services.pyq_engine import run_pyq_analysis
from services.text_match import find_acronyms

DATA = Path(__file__).parent / "data" / "matching_evaluation.json"


def evaluate() -> dict:
    right_topic = total = pairs_found = pairs_right = pairs_expected = 0
    mistakes = []
    for subject in json.loads(DATA.read_text(encoding="utf-8"))["subjects"]:
        topics = read_topics({"s": {"text": subject["syllabus"]}})
        questions = subject["questions"]
        matcher = _Matcher(topics, find_acronyms([subject["syllabus"]]))
        for item in questions:
            found = matcher.topic_for_question(f"Q1. {item['q']}")
            ok = found is None if item["topic"] is None else found is not None and found.title.startswith(item["topic"])
            total, right_topic = total + 1, right_topic + ok
            if not ok:
                mistakes.append(f"topic: {item['q']} -> {found and found.title} (expected {item['topic']})")

        # Each question is its own paper here, so any two of them may be joined.
        results = run_pyq_analysis({str(i): {"text": f"Q1. {item['q']}"} for i, item in enumerate(questions)})
        group_of = {int(w["paper"]): number for number, r in enumerate(results) for w in r["wordings"]}
        for a, b in combinations(range(len(questions)), 2):
            same = questions[a].get("same") is not None and questions[a].get("same") == questions[b].get("same")
            joined = group_of.get(a) is not None and group_of.get(a) == group_of.get(b)
            pairs_expected, pairs_found, pairs_right = pairs_expected + same, pairs_found + joined, pairs_right + (same and joined)
            if same != joined:
                mistakes.append(f"{'missed pair' if same else 'wrong pair'}: {questions[a]['q']} | {questions[b]['q']}")
    return {
        "questions": total, "topic_correct": right_topic,
        "pairs_expected": pairs_expected, "pairs_joined": pairs_found, "pairs_correct": pairs_right, "mistakes": mistakes,
    }


if __name__ == "__main__":
    result = evaluate()
    print(f"Right topic (or rightly none): {result['topic_correct']} of {result['questions']}")
    print(f"Reworded pairs found: {result['pairs_correct']} of {result['pairs_expected']}")
    print(f"Joined pairs that were right: {result['pairs_correct']} of {result['pairs_joined']}")
    print("\n".join(result["mistakes"]))
