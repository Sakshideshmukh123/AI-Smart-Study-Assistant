# ExamPrep AI: project build and presentation guide

## 1. Project in one sentence

ExamPrep AI is a Streamlit study assistant that lets a student upload course PDFs, inspect repeated questions across past papers, generate mark-sized draft answers with Gemini, and create an exam revision plan.

## 2. The problem and the solution

**Problem:** Students often keep syllabi, notes, and old question papers in separate files. They spend time searching for recurring topics, deciding what to revise first, and formatting study material.

**Solution:** This app brings those tasks into one workflow. It extracts text from uploaded PDFs, counts repeated question text across PYQ papers, uses Gemini for draft answers and plans, and provides PDF/image exports.

## 3. What is implemented

| Area | What the user can do | Main code |
| --- | --- | --- |
| Home | See document, paper, question, and plan counts | `views/home_view.py` |
| Study Library | Load the included ML demo PDFs or upload syllabus, PYQ, and notes PDFs; preview extracted text metadata and remove files | `views/library_view.py`, `services/pdf_parser.py` |
| PYQ Trends | Extract question-like lines, normalize punctuation/case, count repeats across papers (including reworded questions that share key words), filter by frequency, and mark questions mastered | `views/pyq_view.py`, `services/pyq_engine.py` |
| Answer Studio | Ask Gemini for a 2, 5, or 10 mark-style answer, optionally include uploaded material in the prompt, add rubric/mnemonic/pitfall sections, and export an A4 PDF | `views/answer_view.py`, `services/gemini_service.py`, `services/report_generator.py` |
| Study Planner | Give an exam date, daily hours, and topics; ask Gemini for a plan and export a schedule image and A4 PDF | `views/planner_view.py`, `services/visualizer.py`, `services/report_generator.py` |
| AI Agent | Give one high-level goal; Gemini runs a tool-calling loop (`list_uploaded_documents`, `analyze_pyq_papers`, `search_study_materials`, `save_model_answer_pdf`, `create_study_schedule`), shows an execution trace, and outputs downloadable PDFs/PNG | `views/agent_view.py`, `services/agent_service.py` |

The UI is built with Streamlit. App state is held in `st.session_state` for the active session. PDF text extraction uses pypdf, PDF export uses ReportLab, and the timetable image uses Matplotlib.

## 4. Build and run it

From PowerShell, in the `ExamPrep-AI` folder:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:GEMINI_API_KEY = "your-key"
streamlit run app.py
```

Open `http://localhost:8501`. The sample dataset can demonstrate the Library and PYQ pages without an API key. Gemini-backed answer and planning generation needs a valid API key; the app also has a key-entry control in the top navigation.

## 5. A reliable live demo (about 3 minutes)

1. **Home:** Introduce the goal and the workflow.
2. **Study Library:** Click **Load Sample Dataset**. Mention it loads one syllabus, one set of notes, and three sample question papers from `sample_data/`.
3. **PYQ Trends:** Show extracted/repeated questions, the paper-frequency filter, and the mastery checkbox. Explain that the current matching is exact after simple text normalization.
4. **Answer Studio:** Paste/select one question, pick 5 marks, choose the course-material context, then generate. Show the answer and PDF export. This step needs Gemini configured before the demo.
5. **Study Planner:** Enter a date, hours, and topics, generate the plan, and show the timetable/PDF tabs. This also needs Gemini configured.
6. **Close:** Summarize how document upload leads to prioritization, practice answers, and a revision schedule.

Before presenting, launch the app and click through this path once. For a no-network fallback, demonstrate Library and PYQ using the sample files, and keep screenshots or a previously generated answer/plan available if allowed by your course rules.

## 6. Suggested speaking script

> Good morning. My project is ExamPrep AI, a web-based university exam preparation assistant. I chose this problem because students often have their syllabus, notes, and previous question papers in separate places, which makes it hard to prioritize revision.
>
> The user can upload PDFs or load the included sample Machine Learning dataset. The app extracts their text. In PYQ Trends, it identifies question-like lines and counts questions that repeat across different papers. Students can filter by frequency and track which questions they have revised.
>
> In Answer Studio, the user enters a question, selects the mark weightage, and can include uploaded course material. Gemini creates a structured draft with optional marking guidance, memory hints, and common pitfalls. The student can export it as an A4 PDF. The Study Planner uses the exam date, daily availability, topics, and available PYQ summary to ask Gemini for a revision schedule, then exports an image and PDF.
>
> The application uses Streamlit for the interface, Python modules for PDF parsing and analysis, Gemini for generated study content, ReportLab for PDFs, and Matplotlib for the schedule image. The current version is a prototype: it keeps uploaded data in session memory, and PYQ matching is based on shared key words rather than semantic similarity. The AI output should be reviewed against the official course material.
>
> To conclude, ExamPrep AI turns scattered study documents into a more organized revision workflow: find patterns, practice answers, and plan revision. Thank you. I’m happy to answer questions.

## 7. Explain the technical flow simply

```text
PDF upload or demo sample
        ↓
pypdf extracts text and page count
        ↓
Streamlit session stores documents and user selections
        ├── PYQ engine: parse lines → normalize text → count repeats
        ├── Gemini service: prompt with question/context → draft answer or plan
        └── Export services: ReportLab PDF / Matplotlib PNG
```

`app.py` initializes session state, renders the navigation, and routes to the selected page. The `views/` modules handle UI. The `services/` modules handle parsing, analysis, AI calls, and exports.

## 8. Likely questions and honest answers

**Is this a true AI Agent project?**  
Yes, the **AI Agent** tab runs a genuine Think → Act → Observe tool-calling loop via the Gemini Interactions API (`store=False`). The student gives one goal, Gemini chooses which Python tools to call (`list_uploaded_documents`, `analyze_pyq_papers`, `search_study_materials`, `save_model_answer_pdf`, `create_study_schedule`), observes their JSON outputs, and iterates up to 6 steps. Every tool call and result is shown in the Execution Trace UI.

**Is this a trained AI model?**  
No. The app calls Gemini through its API for answer and schedule generation. The PYQ repetition feature is local Python text processing, not a trained ML model.

**How are repeated questions detected?**  
The parser looks for numbered lines, question marks, or common question verbs. It then compares the key words of questions from different papers and joins those that share at least half of them. Questions that describe the same concept with completely different words are not grouped, and unrelated lines can occasionally be detected as questions.

**Does the app work without an API key?**  
PDF upload, sample loading, and PYQ analysis can work without Gemini. Generating model answers and personalized plans requires a configured Gemini key.

**Where is uploaded data saved?**  
Currently, extracted document text and generated results live in Streamlit session state. This version does not provide a persistent database or user accounts.

**Can I trust the generated answer as final?**  
It is a study draft. Students should verify facts, formulas, and syllabus alignment with their official materials.

**What would you improve next?**  
Add semantic question grouping and explainable matching, persistent user storage, stronger handling of scanned PDFs with OCR, and broader tests for parsing, API errors, and exports.

## 9. Presentation tips

- Start with the student problem, then show the workflow; avoid opening with a list of libraries.
- Demonstrate one complete scenario and narrate what each input changes.
- Distinguish the deterministic Python PYQ analysis from Gemini-generated content.
- Describe the question counter as key-word matching, and show docs/MATCHING_EVALUATION.md for its measured accuracy; do not claim it understands semantic similarity.
- Keep the demo focused. If generation takes time, explain the prompt inputs while it runs.
- Close with one concrete next improvement and invite questions.
