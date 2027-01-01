# ExamPrep AI roadmap

*Empowering Educators. Personalizing Learning. Connecting Knowledge.*

Each phase leaves a working product and ends with passing tests. Phases have no dates, because the schedule has not been agreed.

| Phase | Goal | Status |
| --- | --- | --- |
| 0 | Foundation: analysis, documents, baseline tests | Done |
| 1 | Reliable core and API | Done |
| 2 | Knowledge base (RAG) | Next |
| 3 | First multi-agent workflow | Mostly done early: the Exam Coach |
| 4 | React interface | First part done early: landing page and workspace preview |
| 5 | Personalised learning | Started early: quizzes, levels and adaptive plans |
| 6 | Faculty, institutions and deployment | Planned |

## Migration approach

The current app keeps running while the new one grows beside it.

1. Fix the existing logic, so that bugs are not carried over.
2. Add FastAPI on top of the same `services/` code.
3. Add saved data, RAG and agents behind the API.
4. Build React pages one at a time.
5. Retire the Streamlit app only when React covers its features **and** the change is approved.

A one-step rewrite was rejected. It would leave nothing to demonstrate for a long time and would lose working features.

## Phase 1: reliable core and API (done)

- Fixed bugs B1 to B8. Each has a regression test.
- Added a FastAPI backend that checks Supabase tokens and reads roles from the database.
- Added saved documents with an owner on every row. Tests confirm that one user cannot list, read, delete or analyse another user's files.
- Added limits for upload size, page count and file type.
- Fixed all dependency versions.

Not included: the Streamlit app still keeps documents in the browser session. Connecting it to the saved documents is the first task in Phase 2.

## Phase 2: knowledge base

**Done early:** the Exam Evidence Map, and matching of reworded questions (B9) without AI.

**Also done early:** quizzes for each topic, with scores as a fourth kind of evidence in the map.

| Change | Where |
| --- | --- |
| Save a signed-in user's library through the API | `views/library_view.py`, a small API client |
| Split documents into passages that keep their page number | `backend/app/rag/` |
| Gemini embeddings and ChromaDB, behind small interfaces | `backend/app/rag/` |
| Search route and answers that cite their sources | `backend/app/api/`, `backend/app/services/` |
| Delete a document's passages together with the document | `backend/app/services/documents.py` |
| Compare Gemini embeddings with the current word matching, using [the evaluation](docs/MATCHING_EVALUATION.md) | `services/text_match.py` |

Needs a Gemini API key.

**Done when:** answers cite their source, search never crosses users, and retrieval is measured on a small hand-checked question set.

## Phase 3: first multi-agent workflow

**Done early:** the Exam Coach, with a supervisor, six specialists, a review loop and live events. **Left to do:** the AI Tutor chat page, and testing with a real Gemini key.

LangGraph with Supervisor, Knowledge Intelligence, AI Tutor and Assessment agents, and a visible record of each run.

**Done when:** one request can pass through several agents, and failures and limits are tested.

## Phase 4: React interface
**Done early, on request:** landing page, student and faculty workspaces, themes, and pages for every feature the API already has.

**Left to do:** sign-in with Supabase, live agent activity, and the tutor and quiz pages after Phase 3 adds their agents.

The workspaces are a development preview until sign-in is connected. They must not be opened to the public before then.

## Phase 5: personalised learning
Saved quiz results, the Evaluation, Skill Gap, Learning Planner and Adaptive Revision agents, and charts based on real results.

## Phase 6: faculty, institutions and deployment
Institutions, courses and enrolments, the remaining agents, Docker, automated checks and monitoring. Enterprise training can follow as an extension.

## Decisions made on 1 January 2027

1. Keep Supabase Auth rather than writing a new JWT sign-in.
2. Use Gemini embeddings rather than Sentence Transformers.
3. Keep the name **ExamPrep AI** everywhere.

Removing Streamlit, deleting files and renaming roles will be asked about separately when they come up.
