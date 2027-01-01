"""Writes exam answers with Gemini, using the student's own files as context."""

from services.gemini_service import GeminiService

MAX_CONTEXT_CHARS = 24000


def build_context(documents: dict, max_chars: int = MAX_CONTEXT_CHARS) -> str:
    """Share the limit between files, so that every file is represented."""
    files = [(cat, name, data["text"]) for cat, docs in documents.items() for name, data in docs.items()]
    shares = {}
    remaining = max_chars
    # Shortest first: space a short file does not need goes to the longer ones.
    for position, index in enumerate(sorted(range(len(files)), key=lambda i: len(files[i][2]))):
        shares[index] = min(len(files[index][2]), remaining // (len(files) - position))
        remaining -= shares[index]
    return "\n\n".join(f"[{cat}: {name}]\n{text[:shares[i]]}" for i, (cat, name, text) in enumerate(files))


def write_answer(
    gemini: GeminiService, question: str, marks: str, subject: str = "", context: str = "",
    *, rubric: bool = True, mnemonic: bool = True, pitfalls: bool = True,
) -> str:
    """Return a Markdown answer. Raises GeminiError if Gemini fails."""
    system = (
        "You are a strict, experienced university professor and chief examiner. "
        "Write a high-scoring, structured exam answer formatted strictly for university papers. "
        "Use clear headings, bold keywords, numbered formulas, and bullet points. "
        f"Tailor the depth strictly to the {marks} standard."
    )
    prompt = f"Question: {question}\nMarks: {marks}\nSubject: {subject or 'General'}"
    if context:
        prompt += f"\n\nReference Material from Course Notes & Syllabus:\n{context}"
    if rubric:
        prompt += "\n\nInclude a section: '## Evaluator Marking Scheme' detailing marks distribution."
    if mnemonic:
        prompt += "\n\nInclude a section: '## Exam Hall Memory Trick' with a memorable acronym or mnemonic."
    if pitfalls:
        prompt += "\n\nInclude a section: '## Common Mistakes to Avoid' pointing out where students lose marks."
    return gemini.ask(prompt, system=system)
