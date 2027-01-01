"""
ExamPrep AI — Smart University Exam Preparation Platform
Main Application Orchestrator
"""

import streamlit as st
from config import APP_NAME, CUSTOM_CSS
from views.navbar import open_auth_page, render_navbar
from views.home_view import render_home_view
from views.library_view import render_library_view
from views.pyq_view import render_pyq_view
from views.answer_view import render_answer_view
from views.planner_view import render_planner_view
from views.faculty_view import render_faculty_view
from views.agent_view import render_agent_view
from views.footer import render_footer
from views.auth_view import handle_oauth_return, render_auth_view
from views.profile_view import render_profile_view
from views.admin_view import render_admin_view
from services.auth_service import refresh_user


def init_session_state():
    """Initializes persistent application session state variables."""
    defaults = {
        "documents": {
            "Syllabus": {},
            "PYQ Papers": {},
            "Faculty Notes": {}
        },
        "pyq_results": [],
        "generated_answers": {},
        "study_plan": None,
        "api_key": "",
        "mastered_questions": set(),
        "agent_last_run": None,
        "user": None,
        "active_view": "Home"
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def main():
    # 1. Page Configuration
    st.set_page_config(
        page_title=f"{APP_NAME} — The Student Exam Planner",
        layout="wide",
        initial_sidebar_state="collapsed"
    )

    # 2. Inject Design Theme
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    # 3. Initialize State
    init_session_state()

    handle_oauth_return()

    # Pick up role changes and suspensions while a user is signed in.
    user = st.session_state.user
    if user and not refresh_user(user):
        st.session_state.clear()
        init_session_state()
        st.session_state.auth_notice = "Your session has ended. Please sign in again."
        open_auth_page()

    # 4. Top Header & Navigation Bar
    active_view = render_navbar()

    # Account forms are an in-app page reached from the public site header.
    if st.session_state.get("show_auth_page", False):
        render_auth_view()
        render_footer()
        return

    if st.session_state.user and st.session_state.get("show_profile_page", False):
        render_profile_view()
        render_footer()
        return

    # 5. Route to Active View
    view_routes = {
        "Home": render_home_view,
        "Library": render_library_view,
        "PYQ Trends": render_pyq_view,
        "Answers": render_answer_view,
        "Planner": render_planner_view,
        "Faculty": render_faculty_view,
        "AI Agent": render_agent_view,
        "Admin": render_admin_view
    }

    view_handler = view_routes.get(active_view, render_home_view)
    view_handler()

    # 6. Global Application Footer
    render_footer()


if __name__ == "__main__":
    main()
