"""Profile page shown after sign-in: identity, study details and next steps."""

import html
from datetime import datetime

import streamlit as st
from services.auth_service import ADMIN, STAFF_ROLES, describe_error, update_my_profile
from views.navbar import navigate_to, sign_out


STUDY_YEARS = ["", "1st year", "2nd year", "3rd year", "4th year", "5th year", "Postgraduate", "Other"]

QUICK_ACTIONS = [
    ("Library", "Upload study materials", "Add your syllabus, notes and past papers."),
    ("PYQ Trends", "Find repeated questions", "See what examiners ask most often."),
    ("Planner", "Build a study plan", "Turn your exam date into a timetable."),
]


def _clean(value) -> str:
    """Collapse whitespace and escape user-entered text for use in HTML."""
    return html.escape(" ".join(str(value or "").split()))


def _initials(name: str) -> str:
    parts = name.split()
    letters = parts[0][:1] + (parts[-1][:1] if len(parts) > 1 else "") if parts else "U"
    return letters.upper()


def _joined(user: dict) -> str:
    try:
        return datetime.fromisoformat(user["created_at"]).strftime("%B %Y")
    except (KeyError, TypeError, ValueError):
        return ""


def _profile_fields(user: dict) -> dict:
    """The details that count towards a complete profile, by label."""
    fields = {
        "your name": user.get("full_name"),
        "your college or university": user.get("institution"),
        "your course or department": user.get("course"),
    }
    if user["role"] not in STAFF_ROLES:
        fields["your year of study"] = user.get("study_year")
    return fields


def _render_header(user: dict) -> None:
    study = " · ".join(
        _clean(user.get(key)) for key in ("course", "study_year", "institution") if user.get(key)
    )
    chips = f'<span class="profile-chip profile-chip-role">{_clean(user["role"])}</span>'
    if user.get("requested_role"):
        chips += f'<span class="profile-chip profile-chip-wait">{_clean(user["requested_role"])} access pending</span>'
    joined = _joined(user)
    meta = _clean(user.get("email")) + (f" · Joined {joined}" if joined else "")

    st.html(
        f"""
        <div class="profile-hero">
            <div class="profile-cover"></div>
            <div class="profile-identity">
                <div class="profile-avatar">{_clean(_initials(user["full_name"]))}</div>
                <div class="profile-heading">
                    <div class="profile-name">{_clean(user["full_name"])}</div>
                    <div class="profile-study">{study or "Add your study details to complete your profile"}</div>
                    <div class="profile-meta">{meta}</div>
                </div>
                <div class="profile-chips">{chips}</div>
            </div>
        </div>
        """
    )


def _render_activity() -> None:
    state = st.session_state
    stats = [
        (sum(len(files) for files in state.documents.values()), "Files in library"),
        (len(state.mastered_questions), "Questions mastered"),
        (len(state.generated_answers), "Answers generated"),
        ("Ready" if state.study_plan else "None", "Study plan"),
    ]
    cells = "".join(
        f'<div class="profile-stat"><div class="profile-stat-value">{value}</div>'
        f'<div class="profile-stat-label">{label}</div></div>'
        for value, label in stats
    )
    st.html(f'<div class="profile-section-title">This session</div><div class="profile-stats">{cells}</div>')


def _render_details_form(user: dict) -> None:
    is_staff = user["role"] in STAFF_ROLES
    with st.container(border=True):
        st.markdown("#### Personal details")
        with st.form("profile_form", border=False):
            full_name = st.text_input("Full name", value=user["full_name"], max_chars=120)
            institution = st.text_input(
                "College or university", value=user.get("institution") or "", max_chars=160
            )
            course = st.text_input(
                "Department" if is_staff else "Course",
                value=user.get("course") or "",
                max_chars=160,
                placeholder="e.g. Computer Engineering",
            )
            study_year = user.get("study_year") or ""
            if not is_staff:
                years = STUDY_YEARS if study_year in STUDY_YEARS else STUDY_YEARS + [study_year]
                study_year = st.selectbox(
                    "Year of study", years, index=years.index(study_year),
                    format_func=lambda year: year or "Select your year",
                )
            saved = st.form_submit_button("Save changes", type="primary")

        if not saved:
            return
        if not full_name.strip():
            st.warning("Enter your name.")
            return
        try:
            update_my_profile(user, full_name, institution, course, study_year)
        except Exception as exc:
            st.error(describe_error(exc))
            return
        st.session_state.profile_notice = "Your profile has been saved."
        st.rerun()


def _render_completion(user: dict) -> None:
    fields = _profile_fields(user)
    missing = [label for label, value in fields.items() if not value]
    if not missing:
        return
    percent = round(100 * (len(fields) - len(missing)) / len(fields))
    with st.container(border=True):
        st.html(
            f"""
            <div class="profile-progress-head"><span>Complete your profile</span><b>{percent}%</b></div>
            <div class="profile-progress"><div style="width:{percent}%"></div></div>
            <div class="profile-progress-note">Next, add {missing[0]}.</div>
            """
        )


def _render_next_steps(user: dict) -> None:
    actions = list(QUICK_ACTIONS)
    if user["role"] == ADMIN:
        actions.insert(0, ("Admin", "Manage users", "Review requests and change access."))
    elif user["role"] in STAFF_ROLES:
        actions.insert(0, ("Faculty", "Open the Faculty Hub", "Build question papers and audit the syllabus."))

    with st.container(border=True):
        st.markdown("#### Continue your work")
        for page, label, description in actions[:3]:
            text, button = st.columns([2.3, 1], vertical_alignment="center")
            text.html(f'<div class="profile-action"><b>{label}</b><span>{description}</span></div>')
            if button.button("Open", key=f"profile_go_{page}", use_container_width=True):
                navigate_to(page)
                st.rerun()


def render_profile_view() -> None:
    """Render the signed-in user's own profile."""
    user = st.session_state.user
    notice = st.session_state.pop("profile_notice", None)
    if notice:
        st.success(notice)

    _render_header(user)
    _render_activity()

    left, right = st.columns([1.15, 1], gap="large")
    with left:
        _render_details_form(user)
    with right:
        _render_completion(user)
        _render_next_steps(user)
        if st.button("Sign out", key="profile_sign_out"):
            sign_out(user)
