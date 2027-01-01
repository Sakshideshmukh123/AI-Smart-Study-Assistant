# ExamPrep AI

**Autonomous Multi-Agent Education, Knowledge Intelligence and Competency Development Platform**

*Empowering Educators. Personalizing Learning. Connecting Knowledge.*

ExamPrep AI is a study and teaching assistant for university students and faculty. This repository contains the original Streamlit app, a new React website, the API behind it, and the plan for turning it into a multi-agent platform.

## What makes it different

Most study tools wait for a question. The **Exam Evidence Map** shows what to study next and proves why. It connects every syllabus topic to the past questions that asked it and the notes that explain it, with the file and page for each. Faculty use the same map to find topics their papers never test.

The **Exam Coach** turns that evidence into a plan. Seven agents work as a team, built with LangGraph: a supervisor decides who works next, and a reviewer sends the plan back when it skips a topic that papers ask. **Practice quizzes** made from the student's own notes then change the next plan, so the app keeps learning what the student needs.

All of this runs without AI or an API key, except the AI Tutor. The question matching is [measured](docs/MATCHING_EVALUATION.md).

## What works today

- **Exam Evidence Map:** in the React website, for students and faculty.
- **Exam Coach:** a live view of the agent team, with a day-by-day plan and a quiz.
- **Quizzes and progress:** marked by the server, with the sentence that proves each answer.
- **Library:** upload syllabus, notes and past papers as PDFs.
- **PYQ Trends:** extract exam questions and count repeats across papers, including reworded ones.
- **Answers:** write 2, 5 or 10 mark answers with Gemini and export them as PDF.
- **Planner:** create a study timetable with Gemini and export it as PDF or PNG.
- **AI Agent:** give one goal and let Gemini choose from five tools. Without a key, a simpler rule-based mode runs instead.
- **Faculty hub:** exam blueprints and a basic syllabus check.
- **React website:** a landing page, plus student and faculty workspaces. Document upload, the Study Agent, model answers, study plans, past paper analysis and question papers use the real API. Everything else is labelled Planned.
- **API:** private document storage, question analysis, answers, agent runs, study plans and question papers. The React website uses it. The Streamlit app does not yet.
- **Accounts:** email and Google sign-in, profiles, roles, and an admin page (Streamlit app only).

## What does not work yet

- RAG with embeddings, the AI Tutor chat page and notes generation are **planned, not built**.
- Live Gemini features have not been tested with a real key yet. Tests use a stand-in.
- The React website has no sign-in yet. Its workspaces open only as a labelled development preview.
- In the Streamlit app, documents, answers and plans are lost when the page is refreshed.
- Questions are matched by shared words, so some links are missed. See the [evaluation](docs/MATCHING_EVALUATION.md).
- Scanned PDFs are not supported.

Bugs and limits are listed in the [codebase analysis](docs/CODEBASE_ANALYSIS.md).

## Run it

You need Python 3.12. The commands are for Windows PowerShell, in this folder.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501. On macOS or Linux, use `venv/bin/python` instead.

To try it quickly, open **Library** and click **Load Sample Dataset**. The library, question analysis and rule-based agent need no keys.

### Run the API (optional)

```powershell
.\venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\venv\Scripts\python.exe -m uvicorn backend.app.main:create_app --factory --reload
```

Open http://localhost:8000/docs for the interactive documentation. The API reads the Supabase settings you already entered for the app, and saves documents in a local SQLite file under `data/`. Every route except the health and status checks needs a Supabase access token, unless the development preview below is on.

To store documents in Supabase instead, run [supabase/documents.sql](supabase/documents.sql) and [supabase/quizzes.sql](supabase/quizzes.sql), and set `DATABASE_URL`.

### Run the React website

You need Node.js 22.12 or newer, and the API packages from the step above. Use two terminals, both starting in this folder.

Terminal 1, the API with the development preview on:

```powershell
$env:DEV_PREVIEW = "true"
.\venv\Scripts\python.exe -m uvicorn backend.app.main:create_app --factory --port 8000
```

Terminal 2, the website:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

`DEV_PREVIEW` lets this computer use the API without signing in. It works only with SQLite and only for requests from the same computer. Never turn it on for a public server.

`npm run build` creates the production files in `frontend/dist`. Workspace previews are closed in that build unless you set `VITE_ENABLE_PREVIEW=true`.

### Settings

[.env.example](.env.example) lists every setting. None of them belong in Git.

- **Gemini:** set `GEMINI_API_KEY` before starting the app, or paste a key under **AI** in the header.
  ```powershell
  $env:GEMINI_API_KEY = "your-key"
  ```
- **Accounts:** add your Supabase details to `.streamlit/secrets.toml` by following [AUTH_SETUP.md](AUTH_SETUP.md). Everything except sign-in works without them.

## Test it

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m pytest
cd frontend
npm test
```

Expected result: **141 passed** for Python and **42 passed** for the website. The tests use no network, keys or real accounts.

## Technology

| Area | Today | Planned |
| --- | --- | --- |
| Interface | React, Vite and Tailwind CSS (preview), Streamlit | React only |
| API | FastAPI | The same |
| AI | LangGraph agent team, Gemini | The same, with more agents |
| Document search | None | ChromaDB |
| Accounts | Supabase Auth | The same |
| Saved documents | SQLAlchemy with SQLite or PostgreSQL (API only) | PostgreSQL |
| Export | ReportLab, Matplotlib | The same |

## Documents

- [PROJECT_ROADMAP.md](PROJECT_ROADMAP.md): phases and the next changes
- [ARCHITECTURE.md](ARCHITECTURE.md): current and planned design
- [docs/MATCHING_EVALUATION.md](docs/MATCHING_EVALUATION.md): how accurate the question matching is
- [docs/CODEBASE_ANALYSIS.md](docs/CODEBASE_ANALYSIS.md): features, bugs and limits
- [AUTH_SETUP.md](AUTH_SETUP.md): accounts and Google sign-in

No licence has been chosen yet.
