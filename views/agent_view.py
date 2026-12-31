"""
Autonomous AI Agent view — plain-English step tracking for students and faculty,
with optional technical details for evaluators.
"""

import streamlit as st
from services.agent_service import run_exam_agent
from views.navbar import navigate_to


DEMO_GOALS = [
    ("Find repeats & build a 7-day plan", "Check my uploaded files, find the most repeated PYQ questions, and build a 7-day study plan."),
    ("Summarize K-Means from my notes", "Search my uploaded syllabus and notes for K-Means and summarize what I need to study."),
    ("Write a 10-mark answer PDF", "Find my highest-frequency PYQ question, write a 10-mark model answer, and save it as a PDF."),
]

FRIENDLY_TOOL_NAMES = {
    "list_uploaded_documents": "Checked your Study Library",
    "analyze_pyq_papers": "Analyzed past question papers for repeats",
    "search_study_materials": "Searched your syllabus & notes",
    "save_model_answer_pdf": "Prepared your printable Model Answer PDF",
    "create_study_schedule": "Built your visual Timetable & Study Plan PDF",
}


def _apply_agent_updates(updates: dict):
    """Syncs artifacts created by agent tools into the rest of the app."""
    if "pyq_results" in updates:
        st.session_state.pyq_results = updates["pyq_results"]

    if "generated_answer" in updates:
        ans = updates["generated_answer"]
        st.session_state.generated_answers[ans["question"]] = {
            "answer": ans["answer"],
            "marks": ans["marks"],
            "subject": ans["subject"],
        }

    if "study_plan" in updates:
        plan = updates["study_plan"]
        st.session_state.study_plan = {
            "text": plan["text"],
            "schedule": plan["schedule"],
            "exam_date": plan["exam_date"],
            "subjects": plan["subjects"],
            "days_left": plan["days_left"],
        }


def _summarize_result(tool_name: str, result: dict) -> str:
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


def render_agent_view():
    """Renders the goal input, plain-English agent steps, and generated downloads."""
    st.markdown("### **AI Study Agent**")
    st.caption(
        "Type what you want to achieve in plain English. The assistant checks your files, "
        "picks the right tools automatically, and prepares your answers or study timetable."
    )

    total_docs = sum(len(v) for v in st.session_state.documents.values())
    if total_docs == 0:
        c_warn, c_btn = st.columns([4, 1.5], vertical_alignment="center")
        with c_warn:
            st.markdown(
                "<div class='notice-info' style='margin-bottom:0;'>Upload your PDFs or load the sample dataset first "
                "so the AI Agent has real materials to analyze.</div>",
                unsafe_allow_html=True,
            )
        with c_btn:
            if st.button("Go to Study Library", use_container_width=True):
                navigate_to("Library")
                st.rerun()
        st.markdown("<div style='height: 0.8rem;'></div>", unsafe_allow_html=True)

    st.markdown("**Quick examples (click to fill):**")
    g_cols = st.columns(3)
    for i, (col, (label, prompt_text)) in enumerate(zip(g_cols, DEMO_GOALS)):
        with col:
            if st.button(label, key=f"demo_goal_{i}", use_container_width=True):
                st.session_state["agent_goal_input"] = prompt_text

    goal = st.text_area(
        "What would you like help with?",
        value=st.session_state.get("agent_goal_input", ""),
        height=90,
        placeholder="Example: Find my most repeated exam questions and make a 7-day study plan.",
    )

    run_btn = st.button("Start AI Agent", type="primary", use_container_width=True)

    if run_btn:
        if not goal.strip():
            st.warning("Please type a goal or click one of the quick examples above.")
            return
        with st.spinner("Working on your goal step by step..."):
            result = run_exam_agent(
                goal=goal.strip(),
                api_key=st.session_state.api_key,
                documents=st.session_state.documents,
            )
        st.session_state.agent_last_run = result
        _apply_agent_updates(result.get("state_updates", {}))

    last_run = st.session_state.get("agent_last_run")
    if not last_run:
        return

    if last_run.get("error"):
        st.error(last_run["error"])

    # Show clearly whether it ran with Gemini LLM or offline Local Agent Mode
    mode = last_run.get("mode", "gemini")
    if mode == "local":
        st.markdown(
            "<div class='notice-info'><b>Mode: Local Agent (No API Key Required)</b> — "
            "Executed real local tools on your uploaded PDFs. Add a free Gemini API key via "
            "<b>Connect AI</b> in the header to enable full LLM reasoning and custom essay answers.</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            "<div class='notice-success'><b>Mode: Live Gemini AI Agent</b> — "
            "Gemini autonomously planned and invoked the tools below.</div>",
            unsafe_allow_html=True,
        )

    # ── Plain-English Step Timeline ──
    trace = last_run.get("trace", [])
    if trace:
        st.markdown(f"#### **What the AI Agent Did ({len(trace)} step(s))**")
        for idx, step in enumerate(trace, 1):
            friendly_title = FRIENDLY_TOOL_NAMES.get(step["tool"], step["tool"])
            summary = _summarize_result(step["tool"], step["result"])
            st.markdown(
                f"""
                <div class="question-item-card" style="padding:0.9rem 1.2rem; margin-bottom:0.55rem;">
                    <div style="font-weight:700; color:#0F172A; font-size:0.95rem;">
                        Step {idx}: {friendly_title}
                    </div>
                    <div style="color:#475569; font-size:0.88rem; margin-top:0.2rem;">
                        {summary}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with st.expander("View technical details (tool calls & raw data)", expanded=False):
            for idx, step in enumerate(trace, 1):
                st.markdown(f"**Step {idx} — `{step['tool']}`**")
                c_arg, c_res = st.columns(2)
                with c_arg:
                    st.caption("Inputs")
                    st.json(step["arguments"])
                with c_res:
                    st.caption("Output")
                    st.json(step["result"])

    # ── Final Response ──
    if last_run.get("final_text"):
        st.markdown("#### **Summary for You**")
        st.markdown(
            f"<div class='model-answer-view'>{last_run['final_text']}</div>",
            unsafe_allow_html=True,
        )

    # ── Generated Downloads ──
    updates = last_run.get("state_updates", {})
    ans = updates.get("generated_answer")
    plan = updates.get("study_plan")

    if ans or plan:
        st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)
        st.markdown("#### **Ready to Download**")
        a_col1, a_col2, a_col3 = st.columns(3)

        if ans and ans.get("pdf_bytes"):
            with a_col1:
                st.download_button(
                    "Model Answer (PDF)",
                    data=ans["pdf_bytes"],
                    file_name="Agent_Model_Answer.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

        if plan and plan.get("pdf_bytes"):
            with a_col2:
                st.download_button(
                    "Study Plan (PDF)",
                    data=plan["pdf_bytes"],
                    file_name="Agent_Study_Plan.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

        if plan and plan.get("img_bytes"):
            with a_col3:
                st.download_button(
                    "Timetable Image (PNG)",
                    data=plan["img_bytes"],
                    file_name="Agent_Timetable.png",
                    mime="image/png",
                    use_container_width=True,
                )
            st.image(plan["img_bytes"], caption="Visual timetable created by AI Agent", use_container_width=True)
