"""Question paper blueprints, with or without Gemini."""

from services.gemini_service import GeminiService


def build_local_blueprint(subject: str, total_marks: int, duration: str, topics: list[str], pyq_results: list[dict]) -> str:
    """Generates a structured question-paper blueprint offline when no API key is configured."""
    pool = topics if topics else [
        "Core Foundations & Definitions",
        "Algorithms & Methodology",
        "Applied Problem Solving",
        "Evaluation Metrics & Analysis",
    ]
    if total_marks == 50:
        a_count, b_count, c_count = 5, 4, 2
    elif total_marks == 70:
        a_count, b_count, c_count = 5, 4, 4
    else:
        a_count, b_count = 5, 6
        c_count = 6

    lines = [
        f"## Examination Question Paper Blueprint — {subject}",
        f"- **Total Marks:** {total_marks}",
        f"- **Duration:** {duration}",
        f"- **Syllabus Units Referenced:** {len(pool)}",
        "",
        f"## Section A — Short Answer ({a_count} x 2 = {a_count * 2} Marks)",
    ]
    for i in range(a_count):
        topic = pool[i % len(pool)]
        lines.append(f"- Q{i + 1}. Define the core concept and key terminology of **{topic}**.")

    lines.extend(["", f"## Section B — Analytical Questions ({b_count} x 5 = {b_count * 5} Marks)"])
    for i in range(b_count):
        topic = pool[(i + 1) % len(pool)]
        lines.append(f"- Q{i + 1}. Explain the working principle and applications of **{topic}** with an example.")

    lines.extend(["", f"## Section C — Long Descriptive ({c_count} x 10 = {c_count * 10} Marks)"])
    for i in range(c_count):
        topic = pool[(i + 2) % len(pool)]
        lines.append(f"- Q{i + 1}. Critically analyze **{topic}**, including a diagram, comparison, or mathematical formulation.")

    repeated = [r for r in pyq_results if r["frequency"] >= 2]
    if repeated:
        lines.extend([
            "",
            "## Anti-Repetition Note for Faculty",
            f"- {len(repeated)} question(s) were repeated across 2 or more uploaded past papers. "
            "Consider rephrasing or testing higher-order application rather than reusing exact wording.",
        ])

    lines.extend([
        "",
        "## Standard Evaluation Rubric",
        "- **Concept Accuracy & Terminology:** 40%",
        "- **Structure, Steps & Diagrams:** 30%",
        "- **Examples / Real-World Application:** 20%",
        "- **Clarity & Presentation:** 10%",
    ])
    return "\n".join(lines)


def write_blueprint(
    gemini: GeminiService, subject: str, total_marks: int, duration: str, topics: list[str], pyq_results: list[dict]
) -> str:
    """Draft a blueprint with Gemini. Raises GeminiError if Gemini fails."""
    topic_text = "\n".join(f"- {t}" for t in topics) or "General course units"
    repeat_text = "\n".join(
        f"- {r['question']} ({r['frequency']}x)" for r in pyq_results[:6]
    ) or "None provided"
    prompt = (
        f"Create a balanced university exam question paper blueprint.\n"
        f"Course: {subject}\nTotal Marks: {total_marks}\nDuration: {duration}\n\n"
        f"Syllabus Topics:\n{topic_text}\n\n"
        f"Previously Repeated Questions (avoid copying verbatim; test deeper understanding):\n{repeat_text}\n\n"
        "Include:\n"
        "1. Section A (2-mark short questions)\n"
        "2. Section B (5-mark analytical questions)\n"
        "3. Section C (10-mark descriptive/design questions)\n"
        "4. Standard evaluation rubric with percentage weights."
    )
    return gemini.ask(
        prompt,
        system="You are a senior university controller of examinations. Write clear, balanced blueprints in Markdown.",
    )
