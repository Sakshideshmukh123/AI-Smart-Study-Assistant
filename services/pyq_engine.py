"""
Question extraction, normalization, and repetition frequency analysis engine.
"""

import re
from collections import defaultdict

from services.text_match import find_acronyms, key_terms, similarity


def parse_questions_from_text(text: str) -> list[str]:
    """
    Scans raw text from exam papers and extracts candidate question lines.
    
    Args:
        text (str): Extracted PDF content.
        
    Returns:
        list[str]: Clean list of extracted exam questions.
    """
    lines = text.split("\n")
    p_num = re.compile(r"^(?:Q\.?\s*)?(\d+)[.)]\s+(.+)", re.IGNORECASE)
    p_sub = re.compile(r"^\(?([a-z]|i{1,3}|iv|v)\)\s+(.+)", re.IGNORECASE)
    p_end = re.compile(r".+\?\s*$")
    p_verbs = re.compile(
        r"\b(explain|define|describe|discuss|differentiate|compare|write|list|state|"
        r"what is|what are|how does|why is|derive|prove|calculate|find|determine|"
        r"analyze|evaluate|illustrate)\b",
        re.IGNORECASE
    )

    questions = []
    current_q = ""

    for line in lines:
        s = line.strip()
        if len(s) < 10 or s.startswith("--- Page") or re.match(r"^(Time|Max|Note|Section|PART)", s, re.IGNORECASE):
            continue

        is_question = bool(
            p_num.match(s) or p_sub.match(s) or p_end.match(s) or p_verbs.search(s)
        )

        if is_question:
            if current_q and len(current_q) > 15:
                questions.append(current_q.strip())
            current_q = s
        elif current_q:
            current_q += " " + s

    if current_q and len(current_q) > 15:
        questions.append(current_q.strip())

    return questions


def without_number(question: str) -> str:
    """Remove the number or letter in front of a question, such as "Q1." or "(a)"."""
    question = re.sub(r"^(q\.?\s*)?\d+[.)]\s*", "", question.strip(), flags=re.IGNORECASE)
    return re.sub(r"^\(?[a-z]\)\s*", "", question, flags=re.IGNORECASE)


def normalize_question(question: str) -> str:
    """
    Normalizes question string to enable matching across different years and formats.
    """
    q = without_number(question).lower()
    q = re.sub(r"[^\w\s]", "", q)
    return re.sub(r"\s+", " ", q).strip()


# Chosen on the sample papers. See docs/MATCHING_EVALUATION.md before changing it.
SAME_QUESTION = 0.5


def _group_reworded(exact: dict[str, list[tuple[str, str]]]) -> list[list[tuple[str, str]]]:
    """Join questions from different papers that ask the same thing in other words.

    A question joins a group only when it is similar to every question already in
    it. Two questions from one paper are never joined, because an examiner who
    asks twice means two questions.
    """
    acronyms = find_acronyms(q for found in exact.values() for q, _ in found)
    groups = []
    for found in exact.values():
        terms, papers = key_terms(without_number(found[0][0]), acronyms), {paper for _, paper in found}
        best, best_score = None, 0.0
        for group in groups:
            if papers & group["papers"]:
                continue
            score = min(similarity(terms, other) for other in group["terms"])
            if score >= SAME_QUESTION and score > best_score:
                best, best_score = group, score
        if best is None:
            best = {"found": [], "terms": [], "papers": set()}
            groups.append(best)
        best["found"] += found
        best["terms"].append(terms)
        best["papers"] |= papers
    return [group["found"] for group in groups]


def run_pyq_analysis(pyq_docs: dict) -> list[dict]:
    """
    Analyzes uploaded PYQ papers to identify repeated questions, including reworded ones.

    Args:
        pyq_docs (dict): {paper_name: {"text": str, "pages": int}}

    Returns:
        list[dict]: Questions ranked by how many papers ask them. "wordings" keeps
        every original text with its paper, so each match can be checked.
    """
    exact = defaultdict(list)
    for paper_name, data in pyq_docs.items():
        seen = set()
        for q in parse_questions_from_text(data["text"]):
            norm = normalize_question(q)
            if norm and len(norm) > 10 and norm not in seen:
                exact[norm].append((q, paper_name))
                seen.add(norm)

    results = []
    for occurrences in _group_reworded(exact):
        appeared_in = list(dict.fromkeys(paper for _, paper in occurrences))
        best_original = max((q for q, _ in occurrences), key=len)
        results.append({
            "question": best_original,
            "normalized": normalize_question(best_original),
            "frequency": len(appeared_in),
            "total": len(pyq_docs),
            "appeared_in": appeared_in,
            "wordings": [{"question": q, "paper": paper} for q, paper in occurrences],
        })

    # Sort descending: highest frequency first
    results.sort(key=lambda x: x["frequency"], reverse=True)
    return results
