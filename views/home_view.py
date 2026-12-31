"""
Home landing & multi-stakeholder platform overview for ExamPrep AI.
Designed for Students, Faculty, and Academic Institutions (HOD / Coordinators).
"""

import streamlit as st
from views.navbar import navigate_to


def _go(page: str):
    navigate_to(page)
    st.rerun()


def render_home_view():
    """Renders the startup hero banner, stakeholder hubs, live metrics, and quick workflow."""
    st.markdown("""
    <div class="hero-container">
        <div class="hero-badge">Exam Intelligence Platform for Higher Education</div>
        <div class="hero-main-title">
            One smart exam platform for <span>students, faculty & departments.</span>
        </div>
        <div class="hero-main-desc">
            Transform scattered syllabi, lecture notes, and past question papers into actionable preparation.
            Students revise faster with trend analysis and model answers, faculty build balanced paper blueprints,
            and departments monitor syllabus coverage in real time.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Live status metrics
    tot_files = sum(len(d) for d in st.session_state.documents.values())
    pyq_count = len(st.session_state.documents["PYQ Papers"])
    extracted_q_count = len(st.session_state.pyq_results)
    has_plan = "Ready" if st.session_state.study_plan else "Not Created"

    if tot_files == 0:
        st.markdown(
            "<div class='notice-info'><b>Quick Start:</b> Open <b>Library</b> below "
            "and click <b>Load Sample Dataset (1-Click)</b> to explore every student, faculty, "
            "and department feature immediately.</div>",
            unsafe_allow_html=True,
        )

    c1, c2, c3, c4 = st.columns(4)
    metrics = [
        (c1, str(tot_files), "Uploaded Files", "2.4rem"),
        (c2, str(pyq_count), "Past Question Papers", "2.4rem"),
        (c3, str(extracted_q_count), "Questions Indexed", "2.4rem"),
        (c4, has_plan, "Study Timetable", "1.7rem"),
    ]
    for col, value, label, size in metrics:
        with col:
            st.markdown(f"""
            <div class="metric-box-clean">
                <div class="metric-big-num" style="font-size:{size};">{value}</div>
                <div class="metric-sub-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='height: 1.8rem;'></div>", unsafe_allow_html=True)

    # Multi-stakeholder value cards
    st.markdown("### **Built for Every Academic Stakeholder**")
    st.caption("Choose the workspace tailored to your role.")

    roles = [
        (
            "For Students",
            "Study Smarter & Score Higher",
            "Upload notes and PYQs, spot high-priority repeated questions, practice mark-wise answers, and follow visual study plans.",
            "Start Studying",
            "Library",
        ),
        (
            "For Faculty",
            "Design Fair, Balanced Exams",
            "Generate structured 2 / 5 / 10 mark paper blueprints, standardize grading rubrics, and catch over-repeated questions.",
            "Open Faculty Hub",
            "Faculty",
        ),
        (
            "For Departments & HODs",
            "Track Syllabus & Exam Readiness",
            "Audit archive completeness, verify syllabus-to-PYQ coverage rates, and view quality insights across course materials.",
            "View Insights",
            "Faculty",
        ),
    ]

    r_cols = st.columns(3)
    for col, (badge, title, desc, btn_label, target) in zip(r_cols, roles):
        with col:
            st.markdown(f"""
            <div class="card-saas">
                <span class="step-badge">{badge}</span>
                <div class="card-saas-title" style="font-size:1.12rem;">{title}</div>
                <div class="card-saas-desc" style="font-size:0.9rem;">{desc}</div>
            </div>
            """, unsafe_allow_html=True)
            if st.button(btn_label, key=f"role_go_{badge}", use_container_width=True):
                _go(target)

    st.markdown("<div style='height: 1.6rem;'></div>", unsafe_allow_html=True)

    # Guided 4-step student workflow
    st.markdown("### **Core Student Workflow**")
    steps = [
        ("Step 1", "Library", "Upload syllabus, notes, and past exam PDFs — or load the demo dataset.", "Open Library", "Library"),
        ("Step 2", "PYQ Trends", "See repeated questions across years, use flashcards, and track mastery.", "View Trends", "PYQ Trends"),
        ("Step 3", "Answers", "Generate structured 2, 5, or 10 mark answers and download PDFs.", "Open Answers", "Answers"),
        ("Step 4", "Planner", "Enter exam date and daily hours to get a visual timetable and PDF.", "Open Planner", "Planner"),
    ]
    s_cols = st.columns(4)
    for col, (badge, title, desc, btn_label, target) in zip(s_cols, steps):
        with col:
            st.markdown(f"""
            <div class="card-saas">
                <span class="step-badge">{badge}</span>
                <div class="card-saas-title" style="font-size:1.06rem;">{title}</div>
                <div class="card-saas-desc" style="font-size:0.86rem;">{desc}</div>
            </div>
            """, unsafe_allow_html=True)
            if st.button(btn_label, key=f"home_go_{target}", use_container_width=True):
                _go(target)

    # Highlighted AI Agent banner
    st.markdown("""
    <div class="agent-banner">
        <div style="font-size:0.78rem; font-weight:700; color:#0369A1; text-transform:uppercase; letter-spacing:0.5px;">
            Automated Assistant
        </div>
        <div style="font-size:1.35rem; font-weight:800; color:#0F172A; margin:0.25rem 0 0.4rem 0;">
            Let the AI Agent handle the workflow in one goal
        </div>
        <div style="font-size:0.95rem; color:#475569; max-width:820px;">
            Type a single request such as <i>"Find my most repeated exam questions and build a 7-day study plan"</i>.
            The agent automatically inspects your library, runs the right tools, and builds downloadable PDFs and PNG timetables.
            Works in <b>Local Agent Mode</b> with no API key, or upgrades to <b>Live Gemini AI</b> when connected.
        </div>
    </div>
    """, unsafe_allow_html=True)

    col_cta, _ = st.columns([1.4, 3.6])
    with col_cta:
        if st.button("Open AI Agent", type="primary", use_container_width=True):
            _go("AI Agent")
