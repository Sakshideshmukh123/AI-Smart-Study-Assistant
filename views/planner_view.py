"""
Visual study planner view (Timetable Image + A4 PDF export) with interactive subject autofill.
"""

from datetime import datetime, timedelta
import streamlit as st
from services.gemini_service import GeminiError, GeminiService
from services.report_generator import generate_plan_pdf, REPORTLAB_AVAILABLE
from services.study_planner import write_study_plan
from services.syllabus import extract_syllabus_topics
from services.visualizer import generate_schedule_image, MATPLOTLIB_AVAILABLE
from views.pyq_state import current_pyq_results


def render_planner_view():
    """Renders the study planner form, generated schedule table, visual image card, and PDF."""
    st.markdown("### **Visual Study Planner**")
    st.caption("Generate a structured day-by-day revision schedule with a phone-friendly visual image and A4 PDF.")

    # Interactive autofill helper
    default_subjs = "\n".join(extract_syllabus_topics(st.session_state.documents["Syllabus"]))

    col_btn_fill, _ = st.columns([2.5, 4])
    with col_btn_fill:
        if st.button("Auto-fill Sample CS/ML Modules", help="Quickly populates 4 core university modules for testing."):
            st.session_state["preset_planner_subjs"] = (
                "Supervised & Unsupervised Learning\n"
                "K-Means Clustering & PCA\n"
                "Decision Trees & Regularization\n"
                "Model Evaluation Metrics"
            )
            st.rerun()

    preset_val = st.session_state.pop("preset_planner_subjs", default_subjs)

    with st.form("study_plan_form"):
        col1, col2 = st.columns(2)
        with col1:
            exam_date_val = st.date_input(
                "Target Exam Date:",
                value=datetime.today().date() + timedelta(days=14),
                min_value=datetime.today().date() + timedelta(days=1)
            )
            daily_hours_val = st.slider("Daily Study Availability (Hours):", 1, 10, 4)

        with col2:
            subjects_input = st.text_area(
                "Subjects / Units to Cover (One per line):",
                value=preset_val,
                height=110
            )

        submit_plan = st.form_submit_button("Build Visual Study Plan", type="primary", use_container_width=True)

    if submit_plan:
        subjs = [s.strip() for s in subjects_input.split("\n") if s.strip()]
        if not subjs:
            st.error("Please provide at least one subject.")
            return

        gemini = GeminiService(st.session_state.api_key)
        if not gemini.is_connected:
            st.warning("Please configure your Gemini API key in the top right menu.")
            return

        days_until = (exam_date_val - datetime.today().date()).days

        top_qs = [r["question"] for r in current_pyq_results()[:5]]

        with st.spinner("Designing your study schedule..."):
            try:
                plan = write_study_plan(gemini, exam_date_val, days_until, daily_hours_val, subjs, top_qs)
            except GeminiError as exc:
                st.error(str(exc))
                return

        st.session_state.study_plan = {
            "text": plan["text"],
            "schedule": plan["schedule"],
            "exam_date": datetime.combine(exam_date_val, datetime.min.time()),
            "subjects": subjs,
            "days_left": days_until
        }

    # Display Active Plan
    if st.session_state.study_plan:
        plan_obj = st.session_state.study_plan
        st.markdown("<br>", unsafe_allow_html=True)

        t_plan, t_img, t_pdf = st.tabs(["Timetable Overview", "Visual Schedule Image", "Download A4 PDF"])

        with t_plan:
            st.markdown(plan_obj["text"])

        with t_img:
            if not MATPLOTLIB_AVAILABLE:
                st.warning("Matplotlib is required for visual image rendering.")
            elif not plan_obj["schedule"]:
                st.info("Visual image not available for this plan. Try re-generating.")
            else:
                img_data = generate_schedule_image(
                    plan_obj["schedule"],
                    exam_date_str=plan_obj["exam_date"].strftime("%d %B %Y")
                )
                if img_data:
                    st.image(img_data, use_container_width=True, caption="Study Timetable Card — ExamPrep AI")
                    st.download_button(
                        label="Download Timetable Image (PNG)",
                        data=img_data,
                        file_name="StudySchedule.png",
                        mime="image/png"
                    )

        with t_pdf:
            if not REPORTLAB_AVAILABLE:
                st.warning("ReportLab is required for PDF export.")
            else:
                pdf_doc = generate_plan_pdf(
                    plan_obj["text"],
                    plan_obj["subjects"],
                    plan_obj["exam_date"],
                    plan_obj["days_left"]
                )
                st.download_button(
                    label="Download Timetable (PDF)",
                    data=pdf_doc,
                    file_name="ExamStudyPlan.pdf",
                    mime="application/pdf"
                )
