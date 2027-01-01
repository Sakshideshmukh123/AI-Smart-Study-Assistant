# ExamPrep AI architecture

**Autonomous Multi-Agent Education, Knowledge Intelligence and Competency Development Platform**

This document separates what exists **today** from what is **planned**. Planned parts are not built unless the text says so.

## Today

```mermaid
flowchart LR
    U[Browser] --> S[Streamlit app]
    S --> V[views: pages]
    V --> L[services: logic]
    L --> G[Gemini API]
    V --> A[Supabase Auth and profiles table]
    V --> M[(Session memory: documents, answers, plans)]
    R[React website] --> F[FastAPI backend]
    F --> L
    F -. checks the token and role .-> A
    F --> D[(SQLite or PostgreSQL: all study records)]
    F --> O[(Disk: original files)]
    R -. signs in .-> A
```

The Streamlit pages call Python functions directly and keep study data only for the session. The API uses the same functions and saves documents, but Streamlit is not connected to it yet. The React website uses only the API. People sign in with Supabase in the browser, and the API checks the token on every request. For local work, the API's `DEV_PREVIEW` setting accepts requests without a token from the same computer and refuses any database except SQLite.

All routes start with `/api/v1`. The full list with every field is at `/docs` on the running API.

| Routes | Purpose |
| --- | --- |
| `/health`, `/status`, `/auth/config` | Checks and public sign-in settings. No sign-in needed |
| `/me` | The signed-in user and role |
| `/documents`, `/documents/upload`, `/documents/{id}`, `/{id}/file`, `/{id}/process` | Library, original files and reading status |
| `/analysis/questions`, `/analysis/evidence-map` | Repeated questions, and proof for each syllabus topic |
| `/answers`, `/study-plans`, `/blueprints`, `/agent/runs`, `/coach/runs` | Model answers, plans, papers and agents |
| `/student/dashboard`, `/student/analytics`, `/student/activities`, `/student/preferences` | Figures, timeline and time zone |
| `/subjects`, `/subjects/{id}/topics`, `/topics/{id}` | Subjects and topics. `POST /subjects` can add up to 80 topics at once. Without a syllabus file, a subject's topics act as its syllabus |
| `/study/generate` | The AI Study Workspace |
| `/notes`, `/notes/{id}/export` | Notes |
| `/goals`, `/study-tasks`, `/study-sessions` | Goals, planner and focus timer |
| `/quizzes`, `/assessments`, `/assessments/{id}/attempts`, `/attempts`, `/attempts/{id}/submit`, `/attempts/{id}/results` | Quizzes, attempts and results |
| `/recommendations`, `/bookmarks` | Suggestions and saved items |
| `/placement`, `/placement/resume`, `/placement/rounds/{id}` | Placement analysis, the resume text, tests and AI rounds (`services/interviewer.py`, `services/placement_bank.py`) |
| `/videos/{id}/watched`, `/student/rewards` | Lectures watched, streak, points and badges |

Routes from `/student/dashboard` down to `/study-sessions`, and `/assessments`, `/attempts`, `/recommendations` and `/bookmarks`, are for students only.

### Student data

```mermaid
erDiagram
    subjects ||--o{ topics : has
    subjects |o--o{ documents : groups
    subjects |o--o{ notes : groups
    subjects |o--o{ learning_goals : groups
    subjects |o--o{ study_tasks : groups
    subjects |o--o{ study_sessions : groups
    subjects |o--o{ quizzes : groups
    quizzes ||--o{ assessment_attempts : "taken as"
    assessment_attempts ||--o{ question_responses : contains
```

`student_preferences`, `recommendations`, `bookmarks` and `activity_logs` belong to a user. Every table has an owner, and every query filters by it. Deleting a subject keeps its documents, notes, goals, tasks and results.

Rules behind the figures:

- A quiz is an assessment. Its questions and correct answers are stored with it, and the API sends the answers only after an attempt is submitted.
- Retries are saved but do not change averages or levels, because the student has already seen the answers.
- A percentage for a topic or subject needs at least 3 answers. Before that, the page says there are too few.
- The server measures study time. Pauses do not count, and a forgotten timer stops at the planned time.
- Days and streaks follow the student's time zone.

### Where future agents connect

| Place | How |
| --- | --- |
| `backend/app/services/recommendations.py` | Write a class with `name` and `suggest`, and add it to `SOURCES`. Saving, repeats and status already work |
| `backend/app/services/assistant.py` | One entry point for the AI workspace. A LangGraph graph can replace its body without changing the route |
| `services/study_assistant.py` | `find_passages` is the search step. Replace it with embeddings |
| `study_tasks.source` | Marks who planned a task, so a planning agent's tasks can be told apart |
| `activity_logs` | A record of what the student did, for agents to read |

### React website

| Path in `frontend/src` | Contents |
| --- | --- |
| `brand.js` | Product name and wording, in one place |
| `index.css` | Colours, fonts and both themes |
| `components/ui/` | Reusable components |
| `landing/` | Public pages. `content.js` holds the text and the status of every feature |
| `workspace/nav.js` | Sidebar items for each role. An item without a `page` opens a Planned page |
| `workspace/pages/` | Working pages |
| `workspace/Gate.jsx` | Opens a workspace only for the right role |
| `workspace/charts.jsx` | All charts |
| `context/AuthContext.jsx` | Sign-in with Supabase |
| `lib/dates.js` | Dates in the student's time zone |
| `lib/api.js` | The only file that calls the API |

To turn a planned feature into a real one, add its page, register it in `App.jsx`, set `page` in `nav.js`, and update its status in `content.js`.

The API answers once, when an agent run has finished. The website therefore shows only Waiting, Processing, Completed and Failed. The labels for retrieving and executing exist, but need live events from the API first.

## Planned

```mermaid
flowchart TB
    R[React app] --> API[FastAPI]
    ST[Streamlit app, until replaced] --> SV
    API --> SV[Services: business logic]
    API --> ORC[LangGraph: Supervisor and agents]
    ORC --> T[Agent tools]
    T --> SV
    SV --> DB[(PostgreSQL)]
    SV --> RAG[RAG: split, embed, search]
    RAG --> VDB[(ChromaDB)]
    SV --> LLM[LLM provider: Gemini]
    ORC --> LLM
    R --> AUTH[Supabase Auth]
    API -. checks the token .-> AUTH
```

Rules that keep the parts independent:

- **Routes** check input and permissions, then call a service. They contain no business logic.
- **Agents** decide what to do. **Tools** do it by calling the same services as the routes.
- **Services** do not know whether React, Streamlit or an agent called them.
- Only the LLM provider module talks to Gemini, and only the RAG module talks to ChromaDB.

## Proposed folders

```
ExamPrep-AI/
├── app.py, views/, config.py    Streamlit app, kept until React replaces it
├── services/                    Shared logic, kept in place during the move
├── backend/
│   ├── app/
│   │   ├── main.py              Starts FastAPI
│   │   ├── api/                 Routes, one file per area
│   │   ├── core/                Settings, security, errors, logging
│   │   ├── models/              Database tables (SQLAlchemy)
│   │   ├── schemas/             Request and response shapes (Pydantic)
│   │   ├── repositories/        Database queries
│   │   ├── services/            Student features
│   │   ├── llm/                 Gemini provider
│   │   ├── rag/                 Splitting, embeddings, search
│   │   └── agents/
│   │       ├── state.py         Data shared between agents
│   │       ├── registry.py      List of available agents
│   │       ├── workflows/       LangGraph graphs
│   │       ├── tools/           Tools agents may call
│   │       └── <agent>/         One folder per agent
│   └── migrations/              Database changes (Alembic)
├── frontend/src/
│   ├── components/  landing/  workspace/  context/  lib/
├── supabase/                    Database scripts
├── docs/
└── tests/                       Tests for the existing app
```

Folders are created when they have real content, not in advance.

## Main decisions

### Move gradually
FastAPI imports the existing `services/` package. Every service except `auth_service.py` is already free of Streamlit code, so both interfaces can use the same logic. The Streamlit app stays available until React offers the same features.

### Keep Supabase Auth instead of writing JWT sign-in
The requirement is JWT authentication with secure password hashing. Supabase Auth already provides both, plus Google sign-in, and it works today. FastAPI verifies the Supabase token on each request. Writing our own version would add security risk and no benefit.

### PostgreSQL through Supabase, SQLite for tests
The same SQLAlchemy models work with both. Access rules specific to PostgreSQL still need tests against PostgreSQL.

A direct database connection from FastAPI can bypass Supabase's row-level rules. Every query must therefore filter by the verified user or institution, and tests must check this.

### LangGraph for agents, very little LangChain
LangGraph provides routing, shared state and resumable runs. From LangChain we need only the Gemini connector and text splitting.

### Gemini embeddings first
Sentence Transformers needs PyTorch, a very large install. Gemini embeddings need no extra package. They sit behind a small interface, so a local model can replace them if documents must not leave the server.

### ChromaDB behind an interface
ChromaDB is simple to run locally. Each entry stores its owner and course, and each search must filter by them. Supabase also supports vectors through `pgvector`, which would remove one database in production, so the interface keeps that option open.

## Agents

| Agent | Purpose | Phase |
| --- | --- | --- |
| Supervisor | Chooses which agent handles a request | 3 |
| Knowledge Intelligence | Finds answers in documents, with sources | 3 |
| AI Tutor | Explains topics step by step | 3 |
| Assessment | Creates quizzes and MCQs | 3 |
| Evaluation | Marks answers against a rubric | 5 |
| Skill Gap Analysis | Finds weak topics from real results | 5 |
| Learning Planner | Builds and updates study plans | 5 |
| Adaptive Revision | Chooses what to revise next | 5 |
| Teaching | Helps faculty prepare lessons | 6 |
| Classroom Intervention | Shows faculty who may need help | 6 |
| Research | Finds and summarises sources | 6 |
| Translation | Supports other languages | 6 |

Each agent will declare four things in the registry: its name, what it does, the roles allowed to use it, and its tools. Adding an agent should not require changes to the others.

Safety rules for every agent:

- Limits on steps, time and tokens.
- Tools receive the signed-in user from the server, never from the model.
- Document text is treated as information, not as instructions.
- Each run records its tools, results and errors. Failures are shown, never hidden or replaced with invented output.
- Actions that affect other people, such as publishing a grade, need human approval.

## Roles

| Role today | Role in ExamPrep AI | Can see |
| --- | --- | --- |
| Student | Student | Own work |
| Faculty | Faculty | Own courses and their students |
| Department / HOD | Institution Administrator | Own institution |
| Admin | Platform Administrator | Accounts and settings |

Supporting institutions needs new tables for institutions, courses and enrolments. Changing role names needs a database migration, so it waits for its own phase. Roles are always read from the database, never from details a user can edit.

## Privacy

- Student and faculty documents are private to their owner unless shared with a course.
- Deleting a document must also delete its vectors.
- Document text is sent to Gemini to produce answers and embeddings. Users should be told this, and an institution should approve it before real student data is used.
- Logs must not contain document text, tokens or keys.
