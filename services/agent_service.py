"""
Tool-calling AI Agent for ExamPrep AI.

Runs a genuine Think -> Act -> Observe loop using the Gemini Interactions API:
1. Receives a high-level student goal (e.g. "Find repeated PYQs and build a 7-day plan").
2. Gemini decides which Python tool(s) to call next.
3. Our loop executes the tool, records a trace step, and returns the result to Gemini.
4. Repeats until Gemini has enough information to deliver the final answer/artifacts.
"""

import json
from datetime import datetime
from typing import Any

from services.gemini_service import AGENT_MODELS, GeminiService
from services.pyq_engine import run_pyq_analysis
from services.report_generator import generate_answer_pdf, generate_plan_pdf
from services.visualizer import generate_schedule_image

# ── Tool declarations sent to Gemini ─────────────────────────────────────────
AGENT_TOOLS = [
    {
        "type": "function",
        "name": "list_uploaded_documents",
        "description": "Lists all documents currently uploaded in the Study Library (Syllabus, PYQ Papers, Faculty Notes) with page counts.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "type": "function",
        "name": "analyze_pyq_papers",
        "description": "Analyzes uploaded PYQ papers to extract questions and rank how many papers each question repeats in.",
        "parameters": {
            "type": "object",
            "properties": {
                "min_frequency": {
                    "type": "integer",
                    "description": "Minimum number of papers a question must appear in (default 1).",
                }
            },
        },
    },
    {
        "type": "function",
        "name": "search_study_materials",
        "description": "Searches uploaded Syllabus and Faculty Notes for lines containing a keyword or topic.",
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "description": "Topic or keyword to search for (e.g., 'K-Means', 'entropy', 'overfitting').",
                }
            },
            "required": ["keyword"],
        },
    },
    {
        "type": "function",
        "name": "save_model_answer_pdf",
        "description": "Saves a finished exam answer to the Answer Studio and generates a downloadable A4 PDF file.",
        "parameters": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "The exam question."},
                "marks": {"type": "string", "description": "Mark weightage, e.g. '5 Marks' or '10 Marks'."},
                "subject": {"type": "string", "description": "Subject or module name."},
                "answer": {"type": "string", "description": "Full structured Markdown exam answer."},
            },
            "required": ["question", "marks", "answer"],
        },
    },
    {
        "type": "function",
        "name": "create_study_schedule",
        "description": "Generates a downloadable visual PNG timetable and A4 PDF study plan from a day-by-day schedule.",
        "parameters": {
            "type": "object",
            "properties": {
                "exam_date": {"type": "string", "description": "Target exam date (YYYY-MM-DD)."},
                "subjects": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of subjects or units covered.",
                },
                "plan_summary": {
                    "type": "string",
                    "description": "Readable Markdown overview and study tips for the PDF.",
                },
                "schedule": {
                    "type": "array",
                    "description": "List of daily schedule items.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "day": {"type": "integer"},
                            "date": {"type": "string"},
                            "subject": {"type": "string"},
                            "hours": {"type": "number"},
                            "focus": {"type": "string"},
                        },
                        "required": ["day", "date", "subject", "hours", "focus"],
                    },
                },
            },
            "required": ["exam_date", "subjects", "plan_summary", "schedule"],
        },
    },
]

TOOL_LABELS = {
    "list_uploaded_documents": "Checked your Study Library",
    "analyze_pyq_papers": "Analyzed past question papers for repeats",
    "search_study_materials": "Searched your syllabus & notes",
    "save_model_answer_pdf": "Prepared your printable Model Answer PDF",
    "create_study_schedule": "Built your visual Timetable & Study Plan PDF",
}

AGENT_SYSTEM_PROMPT = (
    "You are ExamPrep Agent, an autonomous university exam-preparation AI agent with access to tools. "
    "Always inspect the user's uploaded library using tools before making claims about their documents or PYQs. "
    "Plan your steps logically: check documents, analyze PYQs or search notes as needed, then call "
    "`save_model_answer_pdf` or `create_study_schedule` when the student asks for answers or a timetable. "
    "Never invent files or PYQ frequencies. Finish with a clear, concise summary of what you found and created."
)


def summarize_result(tool_name: str, result: dict) -> str:
    """Turns a raw tool result dict into a short sentence a non-technical reader understands."""
    if "error" in result:
        return result["error"]
    if tool_name == "list_uploaded_documents":
        return f"Found {result.get('total_files', 0)} uploaded file(s) in your Study Library."
    if tool_name == "analyze_pyq_papers":
        return (
            f"Scanned {result.get('total_papers', 0)} paper(s) and found "
            f"{result.get('total_unique_questions', 0)} unique questions."
        )
    if tool_name == "search_study_materials":
        count = len(result.get("matches", []))
        return f"Found {count} matching line(s) for “{result.get('keyword', '')}”."
    if tool_name == "save_model_answer_pdf":
        return f"Saved a {result.get('marks', '')} model answer PDF."
    if tool_name == "create_study_schedule":
        return f"Created a {result.get('days_planned', 0)}-day timetable (PNG + PDF ready)."
    return "Completed."


def _execute_tool(
    name: str,
    args: dict[str, Any],
    documents: dict,
    state_updates: dict[str, Any],
) -> dict[str, Any]:
    """Executes one agent tool locally against the student's session documents."""
    if name == "list_uploaded_documents":
        summary = {}
        for category, files in documents.items():
            summary[category] = [
                {"filename": fname, "pages": info.get("pages", 0)}
                for fname, info in files.items()
            ]
        total = sum(len(v) for v in summary.values())
        return {"total_files": total, "library": summary}

    if name == "analyze_pyq_papers":
        pyq_docs = documents.get("PYQ Papers", {})
        if not pyq_docs:
            return {"error": "No PYQ papers uploaded yet. Ask the user to load documents in Study Library."}
        results = run_pyq_analysis(pyq_docs)
        state_updates["pyq_results"] = results
        min_freq = int(args.get("min_frequency", 1) or 1)
        filtered = [r for r in results if r["frequency"] >= min_freq]
        return {
            "total_papers": len(pyq_docs),
            "total_unique_questions": len(results),
            "top_questions": [
                {
                    "question": r["question"],
                    "frequency": r["frequency"],
                    "appeared_in": r["appeared_in"],
                }
                for r in filtered[:15]
            ],
        }

    if name == "search_study_materials":
        keyword = str(args.get("keyword", "")).strip().lower()
        if not keyword:
            return {"error": "Keyword is required."}
        matches = []
        for category in ("Syllabus", "Faculty Notes"):
            for fname, info in documents.get(category, {}).items():
                for line in info.get("text", "").splitlines():
                    if keyword in line.lower():
                        matches.append({"source": fname, "category": category, "text": line.strip()[:250]})
                        if len(matches) >= 12:
                            return {"keyword": keyword, "matches": matches}
        return {"keyword": keyword, "matches": matches}

    if name == "save_model_answer_pdf":
        question = args.get("question", "Exam Question")
        marks = args.get("marks", "10 Marks")
        subject = args.get("subject", "General")
        answer = args.get("answer", "")
        pdf_bytes = generate_answer_pdf(question, answer, marks.split()[0], subject)
        state_updates["generated_answer"] = {
            "question": question,
            "marks": marks,
            "subject": subject,
            "answer": answer,
            "pdf_bytes": pdf_bytes,
        }
        return {"status": "saved", "question": question, "marks": marks, "pdf_ready": bool(pdf_bytes)}

    if name == "create_study_schedule":
        exam_date_str = args.get("exam_date", "")
        subjects = args.get("subjects", [])
        plan_summary = args.get("plan_summary", "")
        schedule = args.get("schedule", [])
        try:
            exam_dt = datetime.strptime(exam_date_str, "%Y-%m-%d")
        except ValueError:
            exam_dt = datetime.today()
        days_left = max(0, (exam_dt.date() - datetime.today().date()).days)
        img_bytes = generate_schedule_image(schedule, exam_date_str=exam_dt.strftime("%d %B %Y"))
        pdf_bytes = generate_plan_pdf(plan_summary, subjects, exam_dt, days_left)
        state_updates["study_plan"] = {
            "text": plan_summary,
            "schedule": schedule,
            "exam_date": exam_dt,
            "subjects": subjects,
            "days_left": days_left,
            "img_bytes": img_bytes,
            "pdf_bytes": pdf_bytes,
        }
        return {
            "status": "created",
            "days_planned": len(schedule),
            "image_ready": bool(img_bytes),
            "pdf_ready": bool(pdf_bytes),
        }

    return {"error": f"Unknown tool: {name}"}


def _run_tool(name: str, args: dict[str, Any], documents: dict, state_updates: dict[str, Any]) -> dict[str, Any]:
    """Run a tool and report failures as a result, so the agent can correct itself."""
    try:
        return _execute_tool(name, args, documents, state_updates)
    except Exception as err:
        return {"error": f"{name} failed: {err}"}


def _extract_days_from_goal(goal_lower: str) -> int:
    """Extracts requested plan length (e.g. '7-day', '5 days'), defaulting to 7."""
    import re
    match = re.search(r"(\d+)\s*[-\s]?day", goal_lower)
    if match:
        return max(1, min(30, int(match.group(1))))
    return 7


def _extract_search_keyword(goal: str) -> str:
    """Extracts a topic keyword after 'for' / 'about' / 'on' for local notes search."""
    import re
    match = re.search(r"\b(?:for|about|on)\s+([A-Za-z0-9][A-Za-z0-9\- ]{1,30})", goal, re.IGNORECASE)
    if match:
        phrase = match.group(1).strip()
        for stop in (" and ", " from ", " in ", " my ", " using "):
            if stop in phrase.lower():
                phrase = phrase[: phrase.lower().index(stop)].strip()
        return phrase.strip(" .?!")
    return "learning"


def _run_local_agent(goal: str, documents: dict) -> dict[str, Any]:
    """
    Zero-API-key fallback agent that plans and executes real local tools
    based on the student's goal (no external LLM required).
    """
    from datetime import timedelta

    goal_lower = goal.lower()
    trace: list[dict[str, Any]] = []
    state_updates: dict[str, Any] = {}
    summary_parts: list[str] = []

    def run_step(tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        res = _run_tool(tool_name, args, documents, state_updates)
        trace.append({"tool": tool_name, "arguments": args, "result": res})
        return res

    # Step 1: Always inspect the Study Library first
    lib_res = run_step("list_uploaded_documents", {})
    total_files = lib_res.get("total_files", 0)
    if total_files == 0:
        return {
            "final_text": (
                "I checked your Study Library and found **0 uploaded files**. "
                "Please open **Study Library**, upload your PDFs (or click **Load Sample Dataset (1-Click)**), "
                "and run this goal again."
            ),
            "trace": trace,
            "state_updates": state_updates,
            "mode": "local",
            "error": None,
        }

    summary_parts.append(f"Checked your Study Library (**{total_files} file(s)** loaded).")

    # Step 2: Analyze PYQs if requested or needed for an answer / study plan
    wants_pyq = any(k in goal_lower for k in ("pyq", "repeat", "question", "paper", "exam", "plan", "timetable", "schedule", "answer"))
    top_questions: list[dict[str, Any]] = []
    if wants_pyq and documents.get("PYQ Papers"):
        pyq_res = run_step("analyze_pyq_papers", {"min_frequency": 1})
        top_questions = pyq_res.get("top_questions", [])
        repeated = [q for q in top_questions if q["frequency"] >= 2]
        if repeated:
            lines = "\n".join(
                f"- **{q['question']}** (appeared in {q['frequency']} papers)"
                for q in repeated[:5]
            )
            summary_parts.append(f"**Most Repeated Questions ({len(repeated)} repeated):**\n{lines}")
        else:
            summary_parts.append(
                f"Analyzed **{pyq_res.get('total_papers', 0)} PYQ paper(s)** and extracted "
                f"**{pyq_res.get('total_unique_questions', 0)} unique questions**."
            )

    # Step 3: Search Syllabus & Faculty Notes if the user asks to search/summarize a topic
    wants_search = any(k in goal_lower for k in ("search", "find in", "note", "syllabus", "summarize", "summary", "explain", "k-means", "entropy", "overfitting", "decision tree", "svm", "pca"))
    if wants_search:
        keyword = _extract_search_keyword(goal)
        search_res = run_step("search_study_materials", {"keyword": keyword})
        matches = search_res.get("matches", [])
        if matches:
            excerpts = "\n".join(f"- *{m['source']}*: {m['text']}" for m in matches[:5])
            summary_parts.append(f"**Relevant Notes for “{keyword}”:**\n{excerpts}")
        else:
            summary_parts.append(f"No direct matches found for “{keyword}” in your Syllabus or Faculty Notes.")

    # Step 4: Generate a downloadable Model Answer PDF from local notes/syllabus
    wants_answer = any(k in goal_lower for k in ("answer", "pdf", "write a", "10-mark", "10 mark", "5-mark", "5 mark", "2-mark", "2 mark"))
    if wants_answer and not any(k in goal_lower for k in ("plan", "timetable", "schedule")):
        target_q = top_questions[0]["question"] if top_questions else goal
        marks = "10 Marks" if "10" in goal_lower else ("5 Marks" if "5" in goal_lower else "10 Marks")
        kw = target_q.split()[0] if target_q else "learning"
        for candidate in ("K-Means", "Supervised", "Overfitting", "Decision Tree", "SVM", "PCA", "Entropy"):
            if candidate.lower() in target_q.lower():
                kw = candidate
                break
        note_hits = run_step("search_study_materials", {"keyword": kw}).get("matches", [])
        note_body = "\n".join(f"- {m['text']} *(Source: {m['source']})*" for m in note_hits[:6])
        if not note_body:
            note_body = "- Review the corresponding unit in your uploaded Syllabus and Faculty Notes."
        answer_md = (
            f"## Key Study Points (Compiled from Your Uploaded Notes)\n{note_body}\n\n"
            "## Suggested Exam Structure\n"
            "- **Definition:** State the formal concept clearly.\n"
            "- **Core Working / Steps:** Explain the main mechanism or formula.\n"
            "- **Example:** Give one real-world application.\n\n"
            "*Tip: Add a Gemini API key for a full AI-written essay answer.*"
        )
        run_step(
            "save_model_answer_pdf",
            {"question": target_q, "marks": marks, "subject": "Uploaded Course", "answer": answer_md},
        )
        summary_parts.append(f"Prepared a **{marks} Model Answer PDF** for: *{target_q}*")

    # Step 5: Build a real visual PNG timetable + A4 PDF study plan
    wants_plan = any(k in goal_lower for k in ("plan", "timetable", "schedule", "day", "revision"))
    if wants_plan:
        days = _extract_days_from_goal(goal_lower)
        topic_pool = [q["question"][:60] for q in top_questions[: max(1, days - 1)]]
        if not topic_pool:
            topic_pool = ["Unit 1 Review", "Unit 2 Review", "Unit 3 Review", "Unit 4 Review"]

        today = datetime.today().date()
        exam_date = today + timedelta(days=days)
        schedule = []
        subjects_used = []
        for i in range(days):
            day_date = (today + timedelta(days=i)).strftime("%d %b")
            if i == days - 1 and days >= 2:
                subj = "Full Revision"
                focus = "Mock test & review of high-priority repeated questions"
            else:
                focus = topic_pool[i % len(topic_pool)]
                subj = f"Priority Topic {(i % len(topic_pool)) + 1}"
            if subj not in subjects_used:
                subjects_used.append(subj)
            schedule.append(
                {"day": i + 1, "date": day_date, "subject": subj, "hours": 3, "focus": focus}
            )

        plan_lines = "\n".join(
            f"- **Day {s['day']} ({s['date']}):** {s['subject']} ({s['hours']} hrs) — {s['focus']}"
            for s in schedule
        )
        plan_summary = (
            f"## {days}-Day Exam Revision Plan\n\n{plan_lines}\n\n"
            "*Generated in Local Agent Mode using your uploaded PYQ papers. "
            "Add a Gemini API key for deeper AI personalization.*"
        )
        run_step(
            "create_study_schedule",
            {
                "exam_date": exam_date.strftime("%Y-%m-%d"),
                "subjects": subjects_used,
                "plan_summary": plan_summary,
                "schedule": schedule,
            },
        )
        summary_parts.append(f"Created a **{days}-day Study Plan PDF** and **Visual Timetable PNG**.")

    final_text = "\n\n".join(summary_parts) if summary_parts else "Completed inspecting your Study Library."
    final_text += (
        "\n\n---\n*Ran in **Local Agent Mode** (no API key needed). "
        "Add a free Gemini API key to enable full LLM reasoning and custom essay writing.*"
    )

    return {
        "final_text": final_text,
        "trace": trace,
        "state_updates": state_updates,
        "mode": "local",
        "error": None,
    }


def run_exam_agent(
    goal: str,
    api_key: str,
    documents: dict,
    max_steps: int = 6,
) -> dict[str, Any]:
    """
    Runs the tool-calling AI agent loop until completion or max_steps.
    - When a Gemini API key is configured: uses live Gemini function calling.
    - When no API key is configured: automatically runs in Local Agent Mode
      so every tool, trace step, PDF, and PNG timetable still works offline.
    """
    gemini = GeminiService(api_key)
    if not gemini.is_connected:
        return _run_local_agent(goal, documents)

    client = gemini._client
    today = datetime.today().strftime("%Y-%m-%d")
    history: list[dict[str, Any]] = [
        {
            "type": "user_input",
            "content": [{"type": "text", "text": f"Today's date is {today}.\nStudent goal: {goal}"}],
        }
    ]

    trace: list[dict[str, Any]] = []
    state_updates: dict[str, Any] = {}
    final_text = ""

    for _step in range(max_steps):
        interaction = None
        last_err = None
        for model_name in AGENT_MODELS:
            try:
                interaction = client.interactions.create(
                    model=model_name,
                    store=False,
                    input=history,
                    system_instruction=AGENT_SYSTEM_PROMPT,
                    tools=AGENT_TOOLS,
                )
                break
            except Exception as err:
                last_err = err

        if interaction is None:
            return {
                "final_text": final_text,
                "trace": trace,
                "state_updates": state_updates,
                "error": f"Agent API error: {last_err}",
            }

        # Preserve model steps (including thought signatures & function calls) unchanged
        for step in interaction.steps:
            history.append(step.model_dump())

        function_calls = [s for s in interaction.steps if s.type == "function_call"]
        if not function_calls:
            final_text = interaction.output_text or "Completed."
            break

        for fc in function_calls:
            args = fc.arguments if isinstance(fc.arguments, dict) else {}
            result = _run_tool(fc.name, args, documents, state_updates)
            trace.append({"tool": fc.name, "arguments": args, "result": result})
            history.append(
                {
                    "type": "function_result",
                    "name": fc.name,
                    "call_id": fc.id,
                    "result": [{"type": "text", "text": json.dumps(result)}],
                }
            )
    else:
        final_text = "Reached maximum reasoning steps. Check the tool trace below for completed actions."

    return {
        "final_text": final_text,
        "trace": trace,
        "state_updates": state_updates,
        "mode": "gemini",
        "error": None,
    }
