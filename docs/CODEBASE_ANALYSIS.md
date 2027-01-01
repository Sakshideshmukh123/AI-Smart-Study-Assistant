# Codebase analysis

> **Update after Phase 1:** bugs B1 to B8 are fixed and covered by `tests/test_regressions.py`. B9 was fixed later, with key-word matching ([evaluation](MATCHING_EVALUATION.md)). Also fixed: deleted files returning, scanned PDFs reported as processed, text from question papers placed in HTML without escaping, the blueprint PDF title, and unfixed dependency versions. The rest of this document describes the code as it was reviewed.

Reviewed on 1 January 2027, before any migration work. Statements marked **tested** are covered by the test suite. The others come from reading the code.

## Summary

ExamPrep AI is a working Streamlit application of about 4,300 lines of Python. It handles PDF text extraction, question analysis, Gemini-written answers and study plans, PDF and PNG export, a tool-calling agent, and Supabase accounts with roles.

It is a good base for the planned platform, because most of the logic is already separate from the interface. Three things limit it today:

1. **Its main analysis feature finds no repeated questions in its own sample papers.** Only exact wording matches.
2. **Study data is not saved.** Documents, answers and plans disappear when the browser is refreshed.
3. **It has no retrieval (RAG).** Answers use the first part of each file, not the relevant part.

## Technology in use

| Area | Current | Notes |
| --- | --- | --- |
| Interface | Streamlit 1.67, custom CSS in `config.py` | No separate frontend |
| Backend | Python 3.12 modules called directly by the interface | No API |
| AI | Gemini through `google-genai` 3.6 | No LangChain or LangGraph |
| Accounts | Supabase Auth and one PostgreSQL table, `profiles` | Email, password and Google |
| PDF reading | `pypdf` | No OCR for scanned files |
| Export | ReportLab (PDF), Matplotlib (PNG) | |
| Tests | None before this step | |
| Deployment | No Docker or CI files | |

`requirements.txt` has no fixed versions, so two installs can give different results.

## Structure

```
ExamPrep-AI/
├── app.py                  Starts the app, holds session state, chooses the page
├── config.py               App name and all CSS
├── services/               Logic (only auth_service.py depends on Streamlit)
├── views/                  One file per page, plus the header and footer
├── supabase/schema.sql     Profiles table, roles and access rules
├── sample_data/            Five sample PDFs, made by generate_test_data.py
└── tests/                  Added in this step
```

## Existing features

| Feature | Status | How it works |
| --- | --- | --- |
| PDF library | Working, **tested** | Extracts text into the browser session |
| Question extraction | Working, **tested** | Regular expressions find numbered lines, question marks and verbs such as "explain" |
| Repeated questions | **Limited, tested** | Exact match after removing case, numbering and punctuation |
| Model answers | Needs a Gemini key | One prompt, with an optional marking scheme and memory aids |
| Study planner | Needs a Gemini key | Reads a JSON schedule from the reply and draws a timetable |
| AI agent | Working, **tested** | Gemini picks from five tools, for up to six steps. The loop was tested with a scripted Gemini reply |
| Offline agent | Working, **tested** | Keyword rules choose the same tools. No AI model is involved, and the app says so |
| Faculty hub | Working | Exam blueprints, a syllabus check by keyword count, and file counts |
| PDF and PNG export | Working, **tested** | See bug B3 |
| Accounts, roles, profile, admin page | Working, **tested** with a stand-in for Supabase | The database enforces the access rules |

**Not present:** MCQ or quiz generation, notes generation, embeddings, a vector database, multiple agents, saved study history, OCR and translation.

No Gemini key was available during this review, so live Gemini output was not checked.

## Gemini integration

- `GeminiService.ask()` tries several models in turn. The answer page, planner and faculty hub use it.
- `ask_stream()` is not used anywhere.
- The agent calls the Gemini client directly and keeps its own model list, so model names live in two files.

## Settings

| Name | Read from | Purpose |
| --- | --- | --- |
| `SUPABASE_URL`, `SUPABASE_KEY` | `.streamlit/secrets.toml` | Accounts (public key only) |
| `APP_URL` | `.streamlit/secrets.toml`, optional | Return address after Google sign-in |
| `GEMINI_API_KEY` | Environment variable, or typed into the app | AI features |

A search of the project for common key formats found no keys in the source code. The Supabase file is ignored by Git.

## Confirmed bugs

Each one was confirmed with a test that failed for the reason given.

| ID | Problem | Effect |
| --- | --- | --- |
| B9 | Reworded questions are not matched | The sample papers show **0 repeated questions**, and PYQ Trends opens with an empty list |
| B1 | A question sent from PYQ Trends is cleared on the next click | "Generate Model Answer" appears to do nothing |
| B5 | Context is limited to 1,500 characters per file and 3,500 in total | With the sample files, the faculty notes never reach Gemini |
| B4 | Gemini errors are returned as normal text | An error can be shown, saved and exported as an "answer" |
| B7 | A tool error is not caught in the agent loop | One bad argument from the model crashes the page |
| B3 | Text such as `x <b` is not escaped for PDF export | The page crashes on some maths or code answers |
| B6 | Analysis is not refreshed when papers change | Results are out of date until "Re-run Analysis" is clicked |
| B2 | Checkboxes are tied to list position, not to the question | Re-running can mark the wrong question as mastered |
| B8 | The planner fills in machine learning topics for any syllabus | Wrong suggestions for other subjects |

## Other issues found by reading

- A file deleted from the library returns while it is still in the upload box, and every uploaded PDF is read again on each click.
- Scanned PDFs give no text but are reported as successfully processed.
- There is no page limit, and only Streamlit's default upload size limit applies.
- Text from PDFs and Gemini is placed in HTML without escaping. Streamlit removes scripts, but a file could still change how the page looks.
- Text inside an uploaded PDF reaches the agent's prompt, so it could try to influence the agent. Current tools only affect the user's own session, which limits the harm.
- The exam blueprint PDF reuses the study plan template, so it is titled "Master Study Timetable".
- Recall tips cover six machine learning topics only. Other questions get generic advice.
- Percentages such as "Exam Readiness" and "Course Archive Readiness" count ticks and files. They do not measure learning.
- `PRESENTATION_GUIDE.md` is out of date: it says there are no accounts, and its demo relies on repeated questions appearing.
- The old README referred to a `LICENSE` file that does not exist.

## What to keep, change or extend

| Part | Decision | Reason |
| --- | --- | --- |
| `pdf_parser`, `report_generator`, `visualizer` | Keep, with small fixes | Working and independent of the interface |
| `pyq_engine` | Keep extraction, extend matching | Add matching by meaning |
| Agent tools in `agent_service` | Keep, split up | They can become shared tools for LangGraph agents |
| Agent loop in `agent_service` | Replace later | LangGraph adds routing, saved state and multiple agents |
| `gemini_service` | Refactor | One place for models, errors and limits |
| `auth_service`, `schema.sql` | Keep the rules, adapt the code | Supabase Auth also works with React and FastAPI |
| `views/`, `config.py` CSS | Keep until React replaces them | They are the working product today |
