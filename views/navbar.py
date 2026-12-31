"""
Universal SaaS-style top navigation header for ExamPrep AI.
"""

import streamlit as st
from services.gemini_service import GeminiService


NAV_OPTIONS = [
    "Home",
    "Library",
    "PYQ Trends",
    "Answers",
    "Planner",
    "Faculty",
    "AI Agent",
]

PAGE_DESCRIPTIONS = {
    "Home": "Platform overview for students, faculty, and departments",
    "Library": "Upload syllabus, notes, and past papers",
    "PYQ Trends": "Analyze repeated exam questions and track mastery",
    "Answers": "Generate mark-wise model answers and export PDF",
    "Planner": "Build a visual timetable and printable study plan",
    "Faculty": "Exam blueprints, syllabus audits, and department insights",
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


def render_navbar() -> str:
    """
    Renders a clean, full-width universal website header with:
      - Vector brand mark & wordmark (left)
      - Crisp underline-style navigation links (center)
      - API status action button (right)
    """
    pending = st.session_state.pop("pending_nav", None)
    if pending in NAV_OPTIONS:
        st.session_state["active_view"] = pending
        st.session_state["main_nav"] = pending

    if "active_view" not in st.session_state or st.session_state["active_view"] not in NAV_OPTIONS:
        st.session_state["active_view"] = "Home"
    if "main_nav" not in st.session_state:
        st.session_state["main_nav"] = st.session_state["active_view"]

    gemini = GeminiService(st.session_state.api_key)
    has_key = gemini.is_connected
    dot_color = "#10B981" if has_key else "#F59E0B"
    status_text = "AI Connected" if has_key else "Connect AI"

    st.markdown('<div class="site-header-anchor"></div>', unsafe_allow_html=True)

    col_logo, col_nav, col_actions = st.columns([2.0, 7.6, 1.8], vertical_alignment="center")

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
            options=NAV_OPTIONS,
            key="main_nav",
            label_visibility="collapsed",
        ) or st.session_state["active_view"]
        st.session_state["active_view"] = selected_page

    with col_actions:
        with st.popover(status_text, use_container_width=True):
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
                st.success("API key is active and ready.")
            else:
                st.info("Get a free key at [Google AI Studio](https://aistudio.google.com/apikey).")

    st.markdown('<div class="site-header-border"></div>', unsafe_allow_html=True)

    page_desc = PAGE_DESCRIPTIONS.get(selected_page, "")
    total_docs = sum(len(v) for v in st.session_state.documents.values())
    st.markdown(
        f"""
        <div class="site-subbar">
            <div class="site-breadcrumb">
                <span class="crumb-root">ExamPrep AI</span>
                <span class="crumb-sep">/</span>
                <span class="crumb-active">{selected_page}</span>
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
