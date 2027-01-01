"""Compares exam text by its key terms. Runs locally, without AI or an API key.

It recognises rewording that keeps the subject words ("Explain K-Means" and
"Describe the K-Means algorithm"). It cannot match two texts that describe the
same idea with completely different words.
"""

import re

# Everyday words, and words that exam questions use whatever their subject is.
_STOP_WORDS = frozenset("""
a about above after all also an and any are as at be been being between both briefly but by can do does done during each
either etc every following for from give given has have help helps how however if in into is it its many may more most much
must neat no not of off on one only or other our over same should so some such suitable than that the their them then there
these they this those through to two under up upon used uses using various very was were what when where whether which while
who why will with within without you your
advantage analyze answer application approach apply aspect basic brief calculate case compare compute concept consider
contrast define definition derive describe detail determine diagram different differentiate difference discuss distinguish
elaborate equation evaluate evaluation example explain feature find formula function illustrate importance important
introduction involve justify kind limitation list main mark mention method name need note outline overview part perform
principle problem procedure prove provide purpose question real real-world reason relevant role short show
significance solve state step step-by-step suggest summarize technique term trace type understand unit use various
way work working world write algorithm
""".split())

_COMPOUND = re.compile(r"\b([bk])\s+(means|medoids|nn|nearest|fold|trees?)\b")
_WORD = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*")
_ACRONYM = re.compile(r"((?:[A-Za-z]+[\s-]+){1,6})\(([A-Z]{2,6})s?\)")


def stem(word: str) -> str:
    """Reduce a word to a rough root, so that "scheduling" matches "schedules"."""
    for ending, replacement in (
        ("isation", "iz"), ("ization", "iz"), ("ising", "iz"), ("izing", "iz"), ("ised", "iz"), ("ized", "iz"),
        ("ises", "iz"), ("izes", "iz"), ("ise", "iz"), ("ize", "iz"),
        ("ations", "at"), ("ation", "at"), ("ating", "at"), ("ated", "at"), ("ates", "at"), ("ate", "at"),
        ("ies", "y"), ("ings", ""), ("ing", ""), ("ed", ""), ("sses", "ss"), ("es", ""), ("s", ""), ("e", ""),
    ):
        if word.endswith(ending) and len(word) - len(ending) >= 3 and not (ending == "s" and word.endswith("ss")):
            word = word[: len(word) - len(ending)] + replacement
            break
    if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "aeiouls":
        word = word[:-1]  # "overfitt" from "overfitting"
    return word


_STOP_STEMS = frozenset(stem(w) for w in _STOP_WORDS)


def find_acronyms(texts) -> dict[str, frozenset[str]]:
    """Learn acronyms the documents explain themselves, such as "Principal Component Analysis (PCA)"."""
    found = {}
    for text in texts:
        for match in _ACRONYM.finditer(text):
            words = re.findall(r"[A-Za-z]+", match.group(1))[-len(match.group(2)):]
            if "".join(w[0] for w in words).upper() == match.group(2):
                found[match.group(2).lower()] = frozenset(stem(w.lower()) for w in words)
    return found


def key_terms(text: str, acronyms: dict[str, frozenset[str]] | None = None) -> frozenset[str]:
    """The subject words of a text, as rough roots. Known acronyms become their full words."""
    lowered = _COMPOUND.sub(r"\1-\2", text.lower().replace("’", "'"))
    terms = set()
    for word in _WORD.findall(lowered):
        parts = re.sub(r"'s?\b", "", word).split("-")
        # Keep "k-means" and "f1-score" together, but split "bias-variance".
        for part in ["".join(parts)] if any(len(p) <= 2 for p in parts) else parts:
            if acronyms and part in acronyms:
                terms |= acronyms[part]
            elif len(part) > 1 and not part.isdigit() and part not in _STOP_WORDS and stem(part) not in _STOP_STEMS:
                terms.add(stem(part))
    return frozenset(terms)


def similarity(a: frozenset[str], b: frozenset[str]) -> float:
    """Share of key terms two texts have in common, from 0 to 1 (Dice coefficient)."""
    return 2 * len(a & b) / (len(a) + len(b)) if a and b else 0.0
