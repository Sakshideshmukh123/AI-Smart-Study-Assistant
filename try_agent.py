"""Run the AI Agent on the sample PDFs with a real Gemini key and check what it did.

    $env:GEMINI_API_KEY = "your-key"
    .\\venv\\Scripts\\python.exe try_agent.py                  # the three checks
    .\\venv\\Scripts\\python.exe try_agent.py "your own goal"  # one goal, no checks

This sends the sample documents' text to Gemini and uses your quota.
"""

import os
import sys
from pathlib import Path

from services.agent_service import TOOL_LABELS, run_exam_agent, summarize_result
from services.pdf_parser import extract_pdf_pages

SAMPLES = Path(__file__).resolve().parent / "sample_data"
SHELVES = {"Syllabus": "Syllabus_*.pdf", "PYQ Papers": "PYQ_*.pdf", "Faculty Notes": "Faculty_Notes_*.pdf"}
# (goal, tools that must succeed, result that must exist)
CHECKS = [
    ("Find my most repeated past paper questions and build a 5-day study plan.", {"analyze_pyq_papers", "create_study_schedule"}, "study_plan"),
    ("Search my notes, write a 5-mark answer on K-Means, and save it as a PDF.", {"search_study_materials", "save_model_answer_pdf"}, "generated_answer"),
    ("Make a 3-question practice quiz from my notes.", {"create_practice_quiz"}, "practice_quiz"),
]


def load_samples() -> dict:
    documents = {}
    for shelf, pattern in SHELVES.items():
        documents[shelf] = {}
        for path in sorted(SAMPLES.glob(pattern)):
            with path.open("rb") as handle:
                text, pages = extract_pdf_pages(handle)
            documents[shelf][path.name] = {"text": text, "pages": pages}
    return documents


def show_step(step: dict) -> None:
    print(f"  - {TOOL_LABELS.get(step['tool'], step['tool'])}: {summarize_result(step['tool'], step['result'])}", flush=True)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not os.environ.get("GEMINI_API_KEY"):
        print("Set GEMINI_API_KEY first. Get a key at https://aistudio.google.com/apikey")
        return 2
    documents = load_samples()
    checks = [(" ".join(sys.argv[1:]), set(), None)] if sys.argv[1:] else CHECKS
    failures = 0
    for goal, tools, output in checks:
        print(f"\nGOAL: {goal}")
        result = run_exam_agent(goal, "", documents, on_step=show_step)
        succeeded = {s["tool"] for s in result["trace"] if "error" not in s["result"]}
        problems = [result["error"]] if result["error"] else []
        if result["mode"] != "gemini":
            problems.append("Gemini was not used")
        if tools - succeeded:
            problems.append(f"tools not completed: {', '.join(sorted(tools - succeeded))}")
        if output and output not in result["state_updates"]:
            problems.append(f"nothing was created for {output}")
        print(f"\n{result['final_text']}\n\n{'FAILED: ' + '; '.join(problems) if problems else 'OK'}")
        failures += bool(problems)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
