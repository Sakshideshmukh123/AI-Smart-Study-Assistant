"""
Faculty & Institution Hub for ExamPrep AI.
Helps professors and department heads:
  1. Build balanced university question-paper blueprints (2 / 5 / 10 mark sections) with PDF export.
  2. Audit syllabus coverage vs. repeated PYQ patterns.
  3. View department-level exam readiness insights.
"""

import re
from datetime import datetime
import streamlit as st
from services.gemini_service import GeminiService
from services.pyq_engine import run_pyq_analysis
from services.report_generator import generate_plan_pdf, REPORTLAB_AVAILABLE
from views.navbar import navigate_to


def _extract_syllabus_topics(syllabus_docs: dict) -> list[str]:
    """Extracts unit/topic headings from uploaded syllabus PDFs."""
    topics = []
    for info in syllabus_docs.values():
        for raw_line in info.get("text", "").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("--- Page"):
                continue
            if re.match(r"^(Unit|Module|Chapter)\s*\d+", line, re.IGNORECASE):
                topics.append(line[:90])
            elif line.startswith("•") and len(line) > 15:
                topics.append(line.lstrip("• ").split(":")[0][:60])
    # Deduplicate while preserving order
    return list(dict.fromkeys(topics))[:12]


def _build_local_blueprint(subject: str, total_marks: int, duration: str, topics: list[str], pyq_results: list[dict]) -> str:
    """Generates a structured question-paper blueprint offline when no API key is configured."""
    pool = topics if topics else [
        "Core Foundations & Definitions",
        "Algorithms & Methodology",
        "Applied Problem Solving",
        "Evaluation Metrics & Analysis",
    ]
    if total_marks == 50:
        a_count, b_count, c_count = 5, 4, 2
    elif total_marks == 70:
        a_count, b_count, c_count = 5, 4, 4
    else:
        a_count, b_count = 5, 6
        c_count = 6

    lines = [
        f"## Examination Question Paper Blueprint — {subject}",
        f"- **Total Marks:** {total_marks}",
        f"- **Duration:** {duration}",
        f"- **Syllabus Units Referenced:** {len(pool)}",
        "",
        f"## Section A — Short Answer ({a_count} x 2 = {a_count * 2} Marks)",
    ]
    for i in range(a_count):
        topic = pool[i % len(pool)]
        lines.append(f"- Q{i + 1}. Define the core concept and key terminology of **{topic}**.")

    lines.extend(["", f"## Section B — Analytical Questions ({b_count} x 5 = {b_count * 5} Marks)"])
    for i in range(b_count):
        topic = pool[(i + 1) % len(pool)]
        lines.append(f"- Q{i + 1}. Explain the working principle and applications of **{topic}** with an example.")

    lines.extend(["", f"## Section C — Long Descriptive ({c_count} x 10 = {c_count * 10} Marks)"])
    for i in range(c_count):
        topic = pool[(i + 2) % len(pool)]
        lines.append(f"- Q{i + 1}. Critically analyze **{topic}**, including a diagram, comparison, or mathematical formulation.")

    repeated = [r for r in pyq_results if r["frequency"] >= 2]
    if repeated:
        lines.extend([
            "",
            "## Anti-Repetition Note for Faculty",
            f"- {len(repeated)} question(s) were repeated across 2 or more uploaded past papers. "
            "Consider rephrasing or testing higher-order application rather than reusing exact wording.",
        ])

    lines.extend([
        "",
        "## Standard Evaluation Rubric",
        "- **Concept Accuracy & Terminology:** 40%",
        "- **Structure, Steps & Diagrams:** 30%",
        "- **Examples / Real-World Application:** 20%",
        "- **Clarity & Presentation:** 10%",
    ])
    return "\n".join(lines)


def render_faculty_view():
    """Renders the Faculty & Institution Hub."""
    st.markdown("### **Faculty & Department Hub**")
    st.caption(
        "Built for professors, exam coordinators, and department heads to design balanced papers, "
        "audit syllabus coverage, and track preparation readiness."
    )

    docs = st.session_state.documents
    syllabus_docs = docs.get("Syllabus", {})
    pyq_docs = docs.get("PYQ Papers", {})
    notes_docs = docs.get("Faculty Notes", {})

    if not pyq_docs and not syllabus_docs:
        c_msg, c_btn = st.columns([4, 1.6], vertical_alignment="center")
        with c_msg:
            st.markdown(
                "<div class='notice-info' style='margin-bottom:0;'>Load the sample dataset or upload your course PDFs "
                "in <b>Library</b> to unlock syllabus coverage audits and paper blueprints.</div>",
                unsafe_allow_html=True,
            )
        with c_btn:
            if st.button("Open Library", use_container_width=True):
                navigate_to("Library")
                st.rerun()
        st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    # Ensure PYQ results are populated if papers exist
    if pyq_docs and not st.session_state.pyq_results:
        st.session_state.pyq_results = run_pyq_analysis(pyq_docs)

    pyq_results = st.session_state.pyq_results
    topics = _extract_syllabus_topics(syllabus_docs)

    tab_blueprint, tab_audit, tab_admin = st.tabs([
        "Paper Blueprint Builder",
        "Syllabus & Repeat Audit",
        "Department Insights",
    ])

    # ── Tab 1: Question Paper Blueprint Builder (Faculty) ─────────────────────
    with tab_blueprint:
        st.markdown("Generate a balanced university exam paper blueprint with section weights and grading rubric.")

        with st.form("faculty_blueprint_form"):
            c1, c2, c3 = st.columns(3)
            with c1:
                subject = st.text_input("Course / Subject Name", value="Machine Learning (CS-701)")
            with c2:
                total_marks = st.selectbox("Total Marks", [50, 70, 100], index=2)
            with c3:
                duration = st.selectbox("Exam Duration", ["1.5 Hours", "2 Hours", "3 Hours"], index=2)

            use_ai = st.checkbox(
                "Use Gemini AI to draft custom questions (falls back to local blueprint if no API key)",
                value=True,
            )
            build_btn = st.form_submit_button("Generate Paper Blueprint", type="primary", use_container_width=True)

        if build_btn:
            gemini = GeminiService(st.session_state.api_key)
            if use_ai and gemini.is_connected:
                topic_text = "\n".join(f"- {t}" for t in topics) or "General course units"
                repeat_text = "\n".join(
                    f"- {r['question']} ({r['frequency']}x)" for r in pyq_results[:6]
                ) or "None provided"
                prompt = (
                    f"Create a balanced university exam question paper blueprint.\n"
                    f"Course: {subject}\nTotal Marks: {total_marks}\nDuration: {duration}\n\n"
                    f"Syllabus Topics:\n{topic_text}\n\n"
                    f"Previously Repeated Questions (avoid copying verbatim; test deeper understanding):\n{repeat_text}\n\n"
                    "Include:\n"
                    "1. Section A (2-mark short questions)\n"
                    "2. Section B (5-mark analytical questions)\n"
                    "3. Section C (10-mark descriptive/design questions)\n"
                    "4. Standard evaluation rubric with percentage weights."
                )
                with st.spinner("Drafting question paper blueprint..."):
                    blueprint_md = gemini.ask(
                        prompt,
                        system="You are a senior university controller of examinations. Write clear, balanced blueprints in Markdown.",
                    )
                mode_label = "Generated with Gemini AI"
            else:
                blueprint_md = _build_local_blueprint(subject, total_marks, duration, topics, pyq_results)
                mode_label = "Generated locally from uploaded syllabus & PYQ data"

            st.session_state["faculty_blueprint"] = {
                "subject": subject,
                "marks": total_marks,
                "duration": duration,
                "text": blueprint_md,
                "mode": mode_label,
            }

        bp = st.session_state.get("faculty_blueprint")
        if bp:
            st.caption(bp["mode"])
            st.markdown(f"<div class='model-answer-view'>{bp['text']}</div>", unsafe_allow_html=True)
            st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
            if REPORTLAB_AVAILABLE:
                pdf_bytes = generate_plan_pdf(
                    bp["text"],
                    [bp["subject"]],
                    datetime.today(),
                    0,
                )
                st.download_button(
                    "Download Blueprint (PDF)",
                    data=pdf_bytes,
                    file_name=f"Exam_Blueprint_{bp['marks']}M.pdf",
                    mime="application/pdf",
                )

    # ── Tab 2: Syllabus & Repeat Audit (Faculty QA) ───────────────────────────
    with tab_audit:
        st.markdown("Check how evenly past papers cover your uploaded syllabus topics and flag over-repeated questions.")

        if not topics:
            st.info("Upload a Syllabus PDF in **Library** to see per-topic coverage metrics.")
        else:
            combined_pyq = " ".join(info.get("text", "").lower() for info in pyq_docs.values())
            rows = []
            covered_count = 0
            for topic in topics:
                keywords = [w.lower() for w in re.findall(r"[A-Za-z]{4,}", topic) if w.lower() not in {"unit", "module", "chapter", "with", "from", "into"}]
                hits = sum(combined_pyq.count(kw) for kw in keywords[:3]) if keywords else 0
                status = "Well Covered" if hits >= 2 else ("Lightly Tested" if hits == 1 else "Untested Gap")
                if hits > 0:
                    covered_count += 1
                rows.append({"Syllabus Topic": topic, "Mentions in PYQs": hits, "Status": status})

            coverage_pct = int((covered_count / len(topics)) * 100) if topics else 0
            m1, m2, m3 = st.columns(3)
            m1.metric("Syllabus Topics Detected", len(topics))
            m2.metric("Topics Tested in PYQs", f"{covered_count} / {len(topics)}")
            m3.metric("Coverage Rate", f"{coverage_pct}%")

            st.progress(coverage_pct / 100)
            st.dataframe(rows, use_container_width=True, hide_index=True)

        repeated = [r for r in pyq_results if r["frequency"] >= 2]
        if repeated:
            st.markdown("#### **Over-Repeated Questions Flagged**")
            for r in repeated[:8]:
                st.markdown(
                    f"""
                    <div class="question-item-card" style="padding:0.95rem 1.2rem;">
                        <span class="badge-priority badge-high">Repeated in {r['frequency']} papers</span>
                        <div style="font-weight:600; color:#0F172A; margin-top:0.35rem;">{r['question']}</div>
                        <div style="font-size:0.82rem; color:#64748B; margin-top:0.25rem;">Papers: {', '.join(r['appeared_in'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # ── Tab 3: Department & Stakeholder Insights (Admin / HOD) ────────────────
    with tab_admin:
        st.markdown("High-level readiness snapshot for Heads of Department, Academic Coordinators, and QA Reviewers.")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Syllabus Files", len(syllabus_docs))
        c2.metric("Faculty Note Packs", len(notes_docs))
        c3.metric("PYQ Archive Papers", len(pyq_docs))
        c4.metric("Unique Questions Indexed", len(pyq_results))

        readiness_score = 0
        if syllabus_docs:
            readiness_score += 30
        if notes_docs:
            readiness_score += 30
        if len(pyq_docs) >= 2:
            readiness_score += 40
        elif len(pyq_docs) == 1:
            readiness_score += 20

        st.markdown(f"**Course Archive Readiness:** {readiness_score}%")
        st.progress(readiness_score / 100)

        chart_data = {
            "Category": ["Syllabus", "Faculty Notes", "PYQ Papers"],
            "Files": [len(syllabus_docs), len(notes_docs), len(pyq_docs)],
        }
        st.bar_chart(chart_data, x="Category", y="Files", color="#0284C7")

        st.markdown("#### **Stakeholder Value Summary**")
        s1, s2, s3 = st.columns(3)
        with s1:
            st.markdown("""
            <div class="card-saas">
                <span class="step-badge">Students</span>
                <div class="card-saas-title" style="font-size:1.05rem;">Focused Preparation</div>
                <div class="card-saas-desc" style="font-size:0.88rem;">
                    Find repeated questions, practice mark-wise answers, and follow visual study schedules.
                </div>
            </div>
            """, unsafe_allow_html=True)
        with s2:
            st.markdown("""
            <div class="card-saas">
                <span class="step-badge">Faculty</span>
                <div class="card-saas-title" style="font-size:1.05rem;">Balanced Assessment</div>
                <div class="card-saas-desc" style="font-size:0.88rem;">
                    Generate exam blueprints, standardize rubrics, and reduce verbatim question repetition.
                </div>
            </div>
            """, unsafe_allow_html=True)
        with s3:
            st.markdown("""
            <div class="card-saas">
                <span class="step-badge">Institutions</span>
                <div class="card-saas-title" style="font-size:1.05rem;">Academic Quality Audit</div>
                <div class="card-saas-desc" style="font-size:0.88rem;">
                    Monitor course archive completeness, syllabus coverage rates, and exam readiness in one place.
                </div>
            </div>
            """, unsafe_allow_html=True)
