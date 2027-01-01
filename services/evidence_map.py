"""Links every syllabus topic to the past questions that ask it and the notes that cover it.

Each link keeps its file and page, so a student can check it. Nothing is predicted:
"not asked" means only that the uploaded papers do not ask it.
"""

import math
import re
from dataclasses import dataclass, field

from services.mastery import NOT_TESTED
from services.pyq_engine import parse_questions_from_text, without_number
from services.text_match import find_acronyms, key_terms

MAX_TOPICS = 80
MAX_NOTES_PER_TOPIC = 5
# A question belongs to a topic when the topic explains at least this share of its key terms.
MIN_COVERAGE = 0.3

_UNIT = re.compile(r"^(?:unit|module|chapter)\s*[-–—:]?\s*(?:\d+|[ivx]+)\b\s*[-–—:.]*\s*(.*)$", re.IGNORECASE)
_BULLET = re.compile(r"^(?:[\x7f•▪●○◦‣·*\uf0a7\uf0b7–-]|\d+(?:\.\d+)+\.?)\s+")
_END_OF_TOPICS = re.compile(
    r"^(?:text\s*books?|references?|reference\s+books?|course\s+outcomes?|suggested\s+reading|recommended\s+books?)\b",
    re.IGNORECASE,
)
_NOTE_HEADING = re.compile(
    r"^(?:#+\s+\S|(?:unit|module|chapter|topic|lecture|section)\s*[-–—:]?\s*(?:\d+|[ivx]+)\b|\d+(?:\.\d+)*[.)]?\s+[A-Z][^.?!]{2,70}$)",
    re.IGNORECASE,
)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")


@dataclass
class Topic:
    title: str
    unit: str
    name: str = ""  # The main phrase, for example "Linear Regression" in a longer list.
    title_terms: frozenset[str] = frozenset()
    terms: frozenset[str] = frozenset()
    text: str = ""
    questions: list[dict] = field(default_factory=list)
    notes: list[dict] = field(default_factory=list)
    notes_status: str = "missing"
    passages: list[dict] = field(default_factory=list)
    saved_key: str = ""  # Set for topics a student saved, so that renaming one keeps its results.

    @property
    def key(self) -> str:
        """Identifies the topic in saved quiz results, so it must not depend on its position."""
        return self.saved_key or make_key(f"{self.unit} {self.title}")


def make_key(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))[:200]


def saved_topic(title: str, unit: str, key: str) -> Topic:
    """A topic from a student's subject. It is used like a line of a syllabus."""
    return Topic(title=title, unit=unit[:120], name=re.split(r"[(,:]", title)[0].strip() or title, text=title, saved_key=key)


def split_pages(text: str) -> list[tuple[int, str]]:
    """Undo the page markers that extract_pdf_pages adds."""
    parts = re.split(r"^--- Page (\d+) ---$", text, flags=re.MULTILINE)
    if len(parts) == 1:
        return [(1, text)]
    return [(int(number), body) for number, body in zip(parts[1::2], parts[2::2])]


def _shorten(text: str, limit: int = 70) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit]
    return cut[: max(cut.rfind(","), cut.rfind(" "))].rstrip(" ,") + "…"


def _unit_topics(unit: str, title: str, bullets: list[str], body: list[str]) -> list[Topic]:
    items = bullets or [s for s in re.split(r"(?<=[.;])\s+(?=[A-Z])", " ".join(body)) if len(s.strip()) > 3]
    if len(items) <= 1 and title:
        # The unit is one topic, so its heading is the best name for it.
        return [Topic(title=title, unit=unit, name=title, text=" ".join([title, *items]))]
    topics = []
    for item in items:
        name, colon, _ = item.partition(":")
        labelled = colon and len(name) <= 70
        topics.append(Topic(
            title=(name if labelled else _shorten(item)).strip().rstrip(".;"), unit=unit,
            name=name if labelled else item.split(",")[0], text=item,
        ))
    return topics


def read_topics(syllabus_docs: dict) -> list[Topic]:
    """Read the topics under each unit heading, or every bullet when there are no units."""
    topics = []
    for doc in syllabus_docs.values():
        lines = [line.strip() for _, page in split_pages(doc["text"]) for line in page.splitlines() if line.strip()]
        has_units = any(_UNIT.match(line) for line in lines)
        unit, title, bullets, body = "", "", [], []
        reading = not has_units
        for line in lines:
            heading = _UNIT.match(line)
            if heading or _END_OF_TOPICS.match(line):
                topics += _unit_topics(unit, title, bullets, body) if reading else []
                unit, title, bullets, body = (line[:120], heading.group(1).strip(), [], []) if heading else ("", "", [], [])
                reading = bool(heading)
            elif not reading:
                continue
            elif _BULLET.match(line):
                bullets.append(_BULLET.sub("", line))
            elif bullets:
                bullets[-1] += " " + line
            elif has_units:
                body.append(line)
        topics += _unit_topics(unit, title, bullets, body) if reading else []
    return list({(t.unit, t.title): t for t in topics if re.search(r"[A-Za-z]{2}", t.title)}.values())[:MAX_TOPICS]


class _Matcher:
    def __init__(self, topics: list[Topic], acronyms: dict):
        self.topics, self.acronyms = topics, acronyms
        for topic in topics:
            topic.terms, topic.title_terms = key_terms(topic.text, acronyms), key_terms(topic.name, acronyms)
        counts = {}
        for topic in topics:
            for term in topic.terms:
                counts[term] = counts.get(term, 0) + 1
        self.counts = counts

    def weight(self, term: str) -> float:
        """Words that few topics share say more than words that many share."""
        return math.log(1 + len(self.topics) / self.counts.get(term, 1))

    def _score(self, topic: Topic, terms: frozenset[str], extra: frozenset[str] = frozenset()) -> float:
        return sum(
            self.weight(t) * (1.5 if t in topic.title_terms else 1) * (2 if t in extra else 1) for t in topic.terms & terms
        )

    def topic_for_question(self, question: str) -> Topic | None:
        terms = key_terms(without_number(question), self.acronyms)
        if not terms:
            return None
        names = lambda topic: bool(topic.saved_key and topic.title_terms) and topic.title_terms <= terms  # noqa: E731
        best = max(self.topics, key=lambda topic: (self._score(topic, terms), names(topic)))
        shared = best.terms & terms
        coverage = sum(map(self.weight, shared)) / sum(map(self.weight, terms))
        specific = len(shared) >= 2 or any(self.counts[t] == 1 for t in shared) or names(best)
        return best if specific and coverage >= MIN_COVERAGE else None

    def mentions(self, topic: Topic, terms: frozenset[str]) -> bool:
        """True when a text names the topic, or uses two terms that only this topic has."""
        names_it = bool(topic.title_terms) and topic.title_terms <= terms
        return names_it or sum(self.counts[t] == 1 for t in topic.terms & terms) >= 2

    def topic_for_passage(self, heading: str, body: str) -> Topic | None:
        heading_terms = key_terms(heading, self.acronyms)
        terms = heading_terms | key_terms(body, self.acronyms)
        candidates = [t for t in self.topics if self.mentions(t, terms)]
        return max(candidates, key=lambda t: self._score(t, terms, heading_terms), default=None)


def _passages(text: str, size: int = 6):
    """Yield (page, heading, sentences), starting a new passage at every heading and page."""
    heading = ""
    for page, body in split_pages(text):
        block = []
        sections = []
        for line in filter(None, (raw.strip() for raw in body.splitlines())):
            if _NOTE_HEADING.match(line) and len(line) <= 120:
                sections.append((heading, block))
                heading, block = line.lstrip("# "), []
            else:
                block.append(line)
        sections.append((heading, block))
        for section_heading, lines in sections:
            sentences = [s for s in _SENTENCE_END.split(" ".join(lines)) if s]
            for start in range(0, len(sentences), size):
                yield page, section_heading, sentences[start : start + size]


def document_topic(key: str, title: str, text: str) -> dict:
    """Treat a whole document as one topic, for a quiz about notes that have no syllabus."""
    passages = [
        {"document": key, "page": page, "text": sentence}
        for page, _, sentences in _passages(text) for sentence in sentences
    ]
    return {
        "key": f"document {key}", "title": title, "unit": "", "paper_count": 0, "questions": [], "notes_status": "covered", "notes": [],
        "quiz": NOT_TESTED, "passages": passages, "syllabus_text": "",
    }


def _page_of(question: str, pages: list[tuple[int, str]]) -> int | None:
    start = " ".join(question.split())[:30]
    return next((number for number, body in pages if start in " ".join(body.split())), None)


def _add_notes(matcher: _Matcher, notes_docs: dict) -> None:
    for doc_key, doc in notes_docs.items():
        for page, heading, sentences in _passages(doc["text"]):
            main = matcher.topic_for_passage(heading, " ".join(sentences))
            for topic in matcher.topics:
                matching = [s for s in sentences if matcher.mentions(topic, key_terms(s, matcher.acronyms))]
                if topic is not main and not matching:
                    continue
                if topic is main:
                    topic.notes_status = "covered"
                elif topic.notes_status == "missing":
                    topic.notes_status = "mentioned"
                for sentence in sentences if topic is main else matching:
                    topic.passages.append({"document": doc_key, "page": page, "text": sentence})
                topic.notes.append({
                    "document": doc_key, "page": page, "heading": heading if topic is main else "",
                    "excerpt": (matching or sentences)[0][:300], "main": topic is main,
                })
    for topic in matcher.topics:
        # Show where the topic is explained before places that only name it.
        topic.notes = sorted(topic.notes, key=lambda n: not n["main"])[:MAX_NOTES_PER_TOPIC]


def _priority(topic: Topic, total_papers: int, quiz: dict) -> str:
    asked = len({q["document"] for q in topic.questions})
    if not asked:
        return "not_asked"
    if topic.notes_status == "missing":
        return "find_notes"
    if quiz["level"] == "weak":
        return "study_first"
    return "study_first" if asked * 2 >= total_papers and quiz["level"] != "strong" else "review"


def build_evidence_map(syllabus: dict, papers: dict, notes: dict, results: dict | None = None, saved: list[Topic] | None = None) -> dict:
    """Each library argument maps a document key to {"text": ...}. The same keys identify the evidence.

    `results` holds quiz results by topic key, from services.mastery. `saved` holds topics that are not in a syllabus file.
    """
    results = results or {}
    topics = read_topics(syllabus)
    known = {t.key for t in topics}
    topics += [t for t in saved or [] if t.key not in known]
    texts = [doc["text"] for shelf in (syllabus, papers, notes) for doc in shelf.values()]
    matcher = _Matcher(topics, find_acronyms(texts))

    unmatched = []
    for doc_key, doc in papers.items():
        pages = split_pages(doc["text"])
        for question in parse_questions_from_text(doc["text"]):
            topic = matcher.topic_for_question(question) if topics else None
            evidence = {"document": doc_key, "page": _page_of(question, pages), "question": question}
            (topic.questions if topic else unmatched).append(evidence)
    _add_notes(matcher, notes)

    rows = [
        {
            "key": t.key, "title": t.title, "unit": t.unit, "paper_count": len({q["document"] for q in t.questions}),
            "priority": _priority(t, len(papers), results.get(t.key, NOT_TESTED)), "questions": t.questions, "notes_status": t.notes_status,
            "notes": [{k: v for k, v in n.items() if k != "main"} for n in t.notes],
            "quiz": results.get(t.key, NOT_TESTED), "passages": t.passages, "syllabus_text": t.text,
        }
        for t in topics
    ]
    # Most asked first. When two topics are equal, the one with weaker notes comes first.
    strength = {"missing": 0, "mentioned": 1, "covered": 2}
    rows.sort(key=lambda r: (-r["paper_count"], -len(r["questions"]), strength[r["notes_status"]]))
    return {"topics": rows, "unmatched_questions": unmatched}
