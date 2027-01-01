"""Creates a day-by-day study plan with Gemini."""

import json
import re
from datetime import date

from services.gemini_service import GeminiService


def write_study_plan(
    gemini: GeminiService, exam_date: date, days_left: int, daily_hours: int, subjects: list[str], questions: list[str]
) -> dict:
    """Return {"text": Markdown, "schedule": list of days}. Raises GeminiError if Gemini fails."""
    pyq_summary = ""
    if questions:
        pyq_summary = "Incorporate these recurring questions:\n" + "\n".join(f"- {q}" for q in questions)

    prompt = f"""Generate a detailed university exam preparation timetable.
Exam Date: {exam_date} (In {days_left} days)
Daily Study Hours: {daily_hours} hours
Subjects: {', '.join(subjects)}

{pyq_summary}

Requirements:
1. Provide a day-by-day table of revision.
2. Reserve the final 2-3 days for mock practice and revision.
3. Include short study tips.
4. Output a JSON block at the end with this format:
```json
{{
  "schedule": [
    {{"day": 1, "date": "Day 1", "subject": "{subjects[0]}", "hours": {daily_hours}, "focus": "Core concepts and definitions"}},
    {{"day": 2, "date": "Day 2", "subject": "{subjects[min(1, len(subjects)-1)]}", "hours": {daily_hours}, "focus": "Algorithms and practice"}}
  ]
}}
```
"""
    reply = gemini.ask(
        prompt,
        system="You are an expert academic strategist. Return clear, motivating plans with the required JSON block.",
    )
    block = re.search(r"```json\s*(.*?)\s*```", reply, re.DOTALL)
    if block:
        try:
            schedule = json.loads(block.group(1)).get("schedule", [])
            return {"text": reply[:block.start()].strip(), "schedule": schedule}
        except (ValueError, AttributeError):
            pass
    return {"text": reply, "schedule": []}
