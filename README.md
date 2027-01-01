# ExamPrep AI

**Exam preparation for engineering students**

*Know what your exams ask, and practise it.*

ExamPrep AI is a study and teaching assistant for university students and faculty. This repository contains the original Streamlit app, a new React website, the API behind it, and the plan for turning it into a multi-agent platform.

## What makes it different

Most study tools wait for a question. The **Exam Evidence Map** shows what to study next and proves why. It connects every syllabus topic to the past questions that asked it and the notes that explain it, with the file and page for each. Faculty use the same map to find topics their papers never test.

The **Exam Coach** turns that evidence into a plan. Seven agents work as a team, built with LangGraph: a supervisor decides who works next, and a reviewer sends the plan back when it skips a topic that papers ask. **Practice quizzes** made from the student's own notes then change the next plan, so the app keeps learning what the student needs.

All of this runs without AI or an API key, except the AI Tutor. The question matching is [measured](docs/MATCHING_EVALUATION.md).

## What works today

**The student workspace** in the React website:

- **Subjects:** 82 core theory subjects from the published NEP syllabus of Sant Gadge Baba Amravati University (SGBAU), for nine branches, by semester, with units and topics. Semesters I to VI are included, and I to V for Electrical. Students can edit them or create their own. The lists are in `frontend/src/lib/` (`semesters.js`, `syllabusCommon.js`, `syllabusBranches.js`). This app is not run by the university.
- **Video Lectures:** 71 free YouTube playlists for 77 subjects, played inside the app, with 711 topics linked to a matching lecture. The links are in `frontend/src/lib/videos.json`. Channels can remove videos, so check the list from time to time.
- **Placement Prep:** an aptitude test and a technical assessment without AI, and a group discussion, project, technical, managerial and HR round with Gemini, based on the student's resume. Each round ends with an analysis, and one page joins them into weak areas and a practice plan.
- **Streaks and Rewards:** points, levels and badges, counted from the activity log.
- **Study Material:** PDF, DOCX and TXT files for each subject, with upload progress, preview and search.
- **Past Papers:** which topics the papers ask and the notes cover, with the proof. A subject's own topics are used until a syllabus is uploaded.
- **Quizzes and Progress:** questions from the student's notes, review of mistakes, and the level in each topic.
- **Ask AI:** questions, explanations, summaries, short notes and exam questions from the student's own files, with sources. Without documents, Gemini answers from general knowledge, and the reply says so.
- **Notes:** Markdown, saving while you type, and export as Markdown or PDF.
- **Dashboard:** four figures, a suggested next step from fixed rules, subjects and recent results.
- **Accounts:** email and Google sign-in with Supabase, and a separate workspace for each role.

Goals, planner, focus timer, bookmarks, activity timeline, Study Agent, Exam Coach, roadmap and revision are built but **switched off**: nothing links to them, and their address still works. To bring one back, move its line from `hidden` to `items` in `frontend/src/workspace/nav.js`. Faculty accounts keep their pages, but the public website is for students only.

Across the project:

- **Exam Evidence Map:** in the React website, for students and faculty.
- **Exam Coach:** a live view of the agent team, with a day-by-day plan and a quiz.
- **Quizzes and progress:** marked by the server, with the sentence that proves each answer.
- **Library (Streamlit):** upload syllabus, notes and past papers as PDFs.
- **PYQ Trends:** extract exam questions and count repeats across papers, including reworded ones.
- **Answers:** write 2, 5 or 10 mark answers with Gemini and export them as PDF.
- **Planner:** create a study timetable with Gemini and export it as PDF or PNG.
- **AI Agent:** give one goal and let Gemini choose from seven tools: list files, analyse papers, search notes, rank topics, make a quiz, write an answer PDF and build a timetable. The Streamlit page shows each step live and remembers the conversation. Without a key, a simpler rule-based mode runs instead.
- **Faculty hub:** exam blueprints and a basic syllabus check.
- **React website:** a landing page, plus student and faculty workspaces.
- **API:** everything the React website shows, private to each user. The Streamlit app does not yet.
- **Admin page:** user roles and accounts (Streamlit app only).

## What does not work yet

- RAG with embeddings, the AI Tutor chat page, classrooms and the faculty dashboard are **planned, not built**. The AI Study Workspace finds passages by shared words, so it is weaker for text that does not use spaces or Latin letters.
- Only the mock interview questions, group discussion and scoring have been tried with a real Gemini key. Automated tests use a stand-in. Run `try_agent.py` to check the AI Agent with your key.
- Sign-in in the React website and the PostgreSQL migration are tested with stand-ins, not yet with a real account or server.
- PowerPoint files are not supported. PDF export of notes supports Latin text only. Use Markdown for other scripts.
- The limit on AI requests is kept in memory, so it restarts with the API and counts separately in each server process.
- Cancelling an AI request stops the wait in the browser. Gemini may still finish it and count it.
- In the Streamlit app, documents, answers and plans are lost when the page is refreshed.
- Questions are matched by shared words, so some links are missed. See the [evaluation](docs/MATCHING_EVALUATION.md).
- Mock interviews judge text only, not voice or body language. Spoken answers depend on the browser.
- The technical assessment has multiple choice questions only. It does not run code.
- Scanned PDFs are not supported.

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

The API updates a local SQLite database when it starts. Existing documents and quiz results are kept.

To use PostgreSQL or Supabase instead, create the tables with one command, and then start the API with the same `DATABASE_URL`:

```powershell
$env:DATABASE_URL = "postgresql://user:password@host:5432/postgres"
.\venv\Scripts\python.exe -m alembic upgrade head
```

Make a backup first if the database already has data. This change cannot be undone with a command. Original files are saved on the API's disk (`UPLOAD_DIR`), so include that folder in backups.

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

`npm run build` creates the production files in `frontend/dist`. Without `DEV_PREVIEW`, the workspaces ask for sign-in. That needs the Supabase settings from the Supabase dashboard.

### Settings

[.env.example](.env.example) lists every setting. None of them belong in Git.

- **Gemini:** set `GEMINI_API_KEY` before starting the app, or paste a key under **AI** in the header.
  ```powershell
  $env:GEMINI_API_KEY = "your-key"
  ```
- **Accounts:** add your Supabase details to `.streamlit/secrets.toml` and run `supabase/schema.sql` in the Supabase SQL Editor. Everything except sign-in works without them.

## Test it

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m pytest
cd frontend
npm run lint
npm test
npm run build
```

Expected result: **246 passed** for Python and **98 passed** for the website. The tests use no network, keys or real accounts.

To check the AI Agent with real Gemini, set your key and run the line below. It sends the sample PDFs' text to Gemini and uses your quota.

```powershell
$env:GEMINI_API_KEY = "your-key"
.\venv\Scripts\python.exe try_agent.py
```

## Technology

| Area | Today | Planned |
| --- | --- | --- |
| Interface | React, Vite and Tailwind CSS, Streamlit | React only |
| API | FastAPI | The same |
| AI | LangGraph agent team, Gemini | The same, with more agents |
| Document search | Shared words | Embeddings with ChromaDB |
| Accounts | Supabase Auth | The same |
| Saved documents | SQLAlchemy and Alembic with SQLite or PostgreSQL (API only) | PostgreSQL |
| Export | ReportLab, Matplotlib | The same |

## Documents

- [ARCHITECTURE.md](ARCHITECTURE.md): parts, data and API routes
- [Architecture diagram](docs/architecture_diagram.png): how the parts fit together
- [docs/MATCHING_EVALUATION.md](docs/MATCHING_EVALUATION.md): how accurate the question matching is

No licence has been chosen yet.

## Put it online

The `Dockerfile` packs the website and the API into one service, and `render.yaml` sets it up on Render. It needs `DATABASE_URL` (PostgreSQL), `SUPABASE_URL`, `SUPABASE_KEY` and `GEMINI_API_KEY`. Run `supabase/schema.sql` first. The other tables are created when the service starts.
