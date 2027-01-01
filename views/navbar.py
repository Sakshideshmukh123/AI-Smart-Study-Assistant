"""
Universal SaaS-style top navigation header for ExamPrep AI.
"""

import streamlit as st
from services.gemini_service import GeminiService
from services.auth_service import ADMIN, STAFF_ROLES, sign_out_user


NAV_OPTIONS = [
    "Home",
    "Library",
    "PYQ Trends",
    "Answers",
    "Planner",
    "Faculty",
    "AI Agent",
    "Admin",
]

PAGE_DESCRIPTIONS = {
    "Home": "Platform overview for students, faculty, and departments",
    "Library": "Upload syllabus, notes, and past papers",
    "PYQ Trends": "Analyze repeated exam questions and track mastery",
    "Answers": "Generate mark-wise model answers and export PDF",
    "Planner": "Build a visual timetable and printable study plan",
    "Faculty": "Exam blueprints, syllabus audits, and department insights",
    "Admin": "Approve staff requests and manage user access",
    "AI Agent": "Run automated multi-step exam preparation with tools",
}

BRAND_MARK_SVG = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" '
    'stroke="white" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M22 10v6M2 10l10-5 10 5-10 5z"/>'
    '<path d="M6 12v5c3 3 9 3 12 0v-5"/>'
    '</svg>'
)


def navigate_to(page_name: str):
    """Queues a page transition safely before the navbar widget instantiates."""
    if page_name in NAV_OPTIONS:
        st.session_state["pending_nav"] = page_name


def open_auth_page(mode: str = "Sign in", portal: str = "user"):
    """Shows the account page. Must run before the auth_mode widget, or be followed by a rerun."""
    st.session_state.show_auth_page = True
    st.session_state.auth_portal = portal
    if portal == "user":
        st.session_state.auth_mode = mode


def close_account_pages():
    """Leaves the sign-in or profile page and returns to the normal page view."""
    st.session_state.show_auth_page = False
    st.session_state.show_profile_page = False


def open_profile_page():
    """Shows the signed-in user's profile."""
    close_account_pages()
    st.session_state.show_profile_page = True


def sign_out(user: dict):
    """Ends the session and returns to the public site."""
    try:
        sign_out_user(user)
    except Exception:
        # Clearing the local session still signs the user out of this app.
        pass
    st.session_state.clear()
    st.rerun()


def render_navbar() -> str:
    """
    Renders a clean, full-width universal website header with:
      - Vector brand mark & wordmark (left)
      - Crisp underline-style navigation links (center)
      - API status action button (right)
    """
    user = st.session_state.get("user") or {}
    nav_options = list(NAV_OPTIONS)
    if user.get("role") not in STAFF_ROLES:
        nav_options.remove("Faculty")
    if user.get("role") != ADMIN:
        nav_options.remove("Admin")

    pending = st.session_state.pop("pending_nav", None)
    if pending in nav_options:
        st.session_state["active_view"] = pending
        st.session_state["main_nav"] = pending
        close_account_pages()
    elif pending == "Faculty":
        # The public Home page links here, but the hub needs a staff account.
        if user:
            st.toast("The Faculty Hub needs Faculty or Department / HOD access.")
        else:
            st.session_state.auth_notice = "Sign in with a Faculty or Department / HOD account to open the Faculty Hub."
            open_auth_page()

    if "active_view" not in st.session_state or st.session_state["active_view"] not in nav_options:
        st.session_state["active_view"] = "Home"
    if st.session_state.get("main_nav") not in nav_options:
        st.session_state["main_nav"] = st.session_state["active_view"]

    # Account pages are not menu items, so no menu item is highlighted on them.
    account_page = None
    if st.session_state.get("show_auth_page"):
        account_page = ("Account", "Sign in or create an account")
    elif user and st.session_state.get("show_profile_page"):
        account_page = ("Profile", "Your details and study activity")
    if account_page:
        st.session_state["main_nav"] = None

    gemini = GeminiService(st.session_state.api_key)
    has_key = gemini.is_connected
    dot_color = "#10B981" if has_key else "#F59E0B"
    status_text = "AI Connected" if has_key else "Connect AI"

    st.markdown('<div class="site-header-anchor"></div>', unsafe_allow_html=True)

    col_logo, col_nav, col_actions = st.columns([1.7, 6.6, 3.0], vertical_alignment="center")

    with col_logo:
        st.markdown(
            f"""
            <div class="site-brand">
                <div class="site-brand-mark">{BRAND_MARK_SVG}</div>
                <div class="site-brand-copy">
                    <div class="site-brand-name">ExamPrep<span>AI</span></div>
                    <div class="site-brand-sub">Student Exam Planner</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_nav:
        selected_page = st.segmented_control(
            "Navigation",
            options=nav_options,
            key="main_nav",
            on_change=close_account_pages,
            label_visibility="collapsed",
        ) or st.session_state["active_view"]
        st.session_state["active_view"] = selected_page

    with col_actions:
        action_ai, action_account = st.columns([1, 2.2])
        with action_ai:
            with st.popover("AI", use_container_width=True):
                st.markdown(
                    f"""
                    <div style="display:flex; align-items:center; gap:0.45rem; margin-bottom:0.4rem;">
                        <span style="width:8px; height:8px; border-radius:50%; background:{dot_color}; display:inline-block;"></span>
                        <span style="font-weight:700; color:#0F172A; font-size:0.95rem;">Google Gemini API Key</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.caption(
                    "Required for Answer Studio, Study Planner, and AI Agent. "
                    "Uploads and PYQ analysis work without a key."
                )

                entered_key = st.text_input(
                    "API Key",
                    value=st.session_state.api_key,
                    type="password",
                    placeholder="Paste your Gemini API key...",
                    label_visibility="collapsed",
                )

                if entered_key != st.session_state.api_key:
                    st.session_state.api_key = entered_key
                    st.rerun()

                if has_key:
                    st.success("API key saved. It is checked when you first use an AI feature.")
                else:
                    st.info("Get a free key at [Google AI Studio](https://aistudio.google.com/apikey).")

        with action_account:
            if user:
                with st.popover(user.get("full_name", "Account"), use_container_width=True):
                    st.caption(user.get("email", ""))
                    st.write(f"Role: **{user.get('role', 'Student')}**")
                    if user.get("requested_role"):
                        st.caption(f"{user['requested_role']} access is waiting for approval.")
                    if st.button("View profile", key="open_profile", use_container_width=True):
                        open_profile_page()
                        st.rerun()
                    if st.button("Sign out", key="sign_out_button", use_container_width=True):
                        sign_out(user)
            else:
                sign_in_col, signup_col = st.columns(2)
                with sign_in_col:
                    if st.button("Log in", key="open_login", use_container_width=True):
                        open_auth_page("Sign in")
                        st.rerun()
                with signup_col:
                    if st.button("Sign up", key="open_signup", type="primary", use_container_width=True):
                        open_auth_page("Create account")
                        st.rerun()

    st.markdown('<div class="site-header-border"></div>', unsafe_allow_html=True)

    page_title, page_desc = account_page or (selected_page, PAGE_DESCRIPTIONS.get(selected_page, ""))
    total_docs = sum(len(v) for v in st.session_state.documents.values())
    st.markdown(
        f"""
        <div class="site-subbar">
            <div class="site-breadcrumb">
                <span class="crumb-root">ExamPrep AI</span>
                <span class="crumb-sep">/</span>
                <span class="crumb-active">{page_title}</span>
                <span class="crumb-desc">{page_desc}</span>
            </div>
            <div class="site-status-pill">
                <span class="status-dot" style="background:{dot_color};"></span>
                <span>{total_docs} file(s) in library</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    return selected_page
