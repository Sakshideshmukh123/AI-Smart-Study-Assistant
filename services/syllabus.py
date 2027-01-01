"""Reads unit and topic headings from uploaded syllabus text."""

import re


def extract_syllabus_topics(syllabus_docs: dict) -> list[str]:
    """Return up to 12 unique headings, in the order they appear."""
    topics = []
    for info in syllabus_docs.values():
        for raw_line in info.get("text", "").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("--- Page"):
                continue
            if re.match(r"^(Unit|Module|Chapter)\s*\d+", line, re.IGNORECASE):
                topics.append(line[:90])
            elif line.startswith("•") and len(line) > 15:
                topics.append(line.lstrip("• ").split(":")[0][:60])
    return list(dict.fromkeys(topics))[:12]
