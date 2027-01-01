"""User and administrator sign-in pages for ExamPrep AI."""

import html
import time

import streamlit as st
from services.auth_service import (
    ADMIN,
    FACULTY,
    HOD,
    OAUTH_PROVIDERS,
    STUDENT,
    describe_error,
    enabled_oauth_providers,
    finish_oauth_sign_in,
    get_supabase_client,
    register_user,
    sign_in_user,
    start_oauth_sign_in,
)
from views.navbar import close_account_pages, navigate_to, open_auth_page, open_profile_page


REGISTER_ROLES = [STUDENT, FACULTY, HOD]

USER_PANEL = """
<div class="auth-welcome-panel">
    <div class="auth-welcome-kicker">EXAMPREP AI · YOUR STUDY WORKSPACE</div>
    <h1>Prepare with a<br><span>clear plan.</span></h1>
    <p>Bring your course materials, past papers, and revision plan together in one place.</p>
    <div class="auth-benefit"><span>01</span><div><b>Find exam patterns</b><small>See questions that recur across past papers.</small></div></div>
    <div class="auth-benefit"><span>02</span><div><b>Practice with purpose</b><small>Build mark-wise answers from your study context.</small></div></div>
    <div class="auth-benefit"><span>03</span><div><b>Stay on schedule</b><small>Turn your exam date into a practical revision plan.</small></div></div>
</div>
"""

ADMIN_PANEL = """
<div class="auth-welcome-panel auth-admin-panel">
    <div class="auth-welcome-kicker">EXAMPREP AI · ADMINISTRATION</div>
    <h1>Manage your<br><span>institution.</span></h1>
    <p>For authorised administrators only.</p>
    <div class="auth-benefit"><span>01</span><div><b>Approve staff access</b><small>Review Faculty and Department / HOD requests.</small></div></div>
    <div class="auth-benefit"><span>02</span><div><b>Manage roles</b><small>Give each person the access they need.</small></div></div>
    <div class="auth-benefit"><span>03</span><div><b>Suspend accounts</b><small>Stop access without deleting the account.</small></div></div>
</div>
"""


GOOGLE_LOGO = (
    '<svg width="18" height="18" viewBox="0 0 48 48">'
    '<path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/>'
    '<path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/>'
    '<path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/>'
    '<path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/>'
    '</svg>'
)


LINKEDIN_LOGO = (
    '<svg width="18" height="18" viewBox="0 0 24 24"><path fill="#0A66C2" d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zm1.78 13.02H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/></svg>'
)

OAUTH_LOGOS = {"google": GOOGLE_LOGO, "linkedin_oidc": LINKEDIN_LOGO}


def _render_oauth_buttons() -> None:
    """Show same-tab provider links. st.link_button would open a second tab."""
    providers = enabled_oauth_providers()
    if not providers:
        return
    links = st.session_state.setdefault("oauth_links", {})
    buttons = ""
    for provider in providers:
        link = links.get(provider)
        if not link or time.time() - link["created"] > 600:
            link = links[provider] = {"url": start_oauth_sign_in(provider), "created": time.time()}
        buttons += (
            f'<a class="auth-oauth-button" href="{html.escape(link["url"])}" target="_self">'
            f"{OAUTH_LOGOS[provider]}<span>Continue with {OAUTH_PROVIDERS[provider]}</span></a>"
        )
    st.markdown(
        f'{buttons}<div class="auth-divider"><span>or use your email</span></div>',
        unsafe_allow_html=True,
    )


def handle_oauth_return() -> None:
    """Complete a Google or LinkedIn sign-in. Must run before the navbar is rendered."""
    params = st.query_params.to_dict()
    if "oauth" not in params and "error" not in params and "code" not in params:
        return
    st.query_params.clear()

    if params.get("code") and params.get("oauth"):
        try:
            user = finish_oauth_sign_in(params["oauth"], params["code"])
        except Exception as exc:
            message = describe_error(exc)
        else:
            _open_workspace(user)
            return
    elif params.get("error") in ("access_denied", "user_cancelled_login", "user_cancelled_authorize"):
        message = "Sign-in was cancelled."
    else:
        message = "Sign-in did not finish. Please try again."
    st.session_state.auth_notice = message
    open_auth_page()


def _open_workspace(user: dict) -> None:
    """Store the session user and open the page that matches their role."""
    st.session_state.user = user
    if user["role"] == ADMIN:
        close_account_pages()
        navigate_to("Admin")
    else:
        open_profile_page()


def _finish_login(user: dict) -> None:
    _open_workspace(user)
    st.rerun()


def _render_login_form(admin_only: bool = False) -> None:
    prefix = "admin" if admin_only else "user"
    with st.form(f"{prefix}_login_form", border=False):
        email = st.text_input(
            "Email address", autocomplete="email", placeholder="you@example.com", key=f"{prefix}_login_email"
        )
        password = st.text_input(
            "Password", type="password", autocomplete="current-password", key=f"{prefix}_login_password"
        )
        submitted = st.form_submit_button(
            "Sign in as administrator" if admin_only else "Sign in", type="primary", use_container_width=True
        )

    if not submitted:
        return
    if not email.strip() or not password:
        st.warning("Enter both your email and password.")
        return
    try:
        with st.spinner("Signing in..."):
            user = sign_in_user(email, password, admin_only=admin_only)
    except Exception as exc:
        st.error(describe_error(exc))
        return
    _finish_login(user)


def _render_register_form() -> None:
    with st.form("register_form", border=False):
        full_name = st.text_input("Full name", autocomplete="name", placeholder="Your name", max_chars=120)
        email = st.text_input(
            "Email address", autocomplete="email", placeholder="you@example.com", key="register_email"
        )
        role = st.selectbox(
            "I am a",
            REGISTER_ROLES,
            help="Faculty and Department / HOD access starts after an administrator approves it.",
        )
        password = st.text_input(
            "Password",
            type="password",
            key="register_password",
            autocomplete="new-password",
            help="Use at least 8 characters.",
        )
        confirm = st.text_input("Confirm password", type="password", autocomplete="new-password")
        submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)

    if not submitted:
        return
    if not full_name.strip() or not email.strip():
        st.warning("Enter your name and email address.")
        return
    if len(password) < 8:
        st.warning("Use a password with at least 8 characters.")
        return
    if password != confirm:
        st.warning("The passwords do not match.")
        return

    try:
        with st.spinner("Creating your account..."):
            response = register_user(full_name, email, password, role)
            # Supabase returns a session only when email confirmation is turned off.
            user = sign_in_user(email, password) if response.session else None
    except Exception as exc:
        st.error(describe_error(exc))
        return

    if user:
        _finish_login(user)
    # Supabase deliberately does not reveal whether the email was already registered.
    st.success(
        "Check your email for a confirmation link, then sign in. "
        "If you already have an account, sign in with your existing password."
    )
    if role != STUDENT:
        st.info(f"You can use the student tools while an administrator reviews your {role} request.")


def render_auth_view() -> None:
    """Render the user or administrator account page."""
    is_admin_page = st.session_state.get("auth_portal") == "admin"

    back_col, _ = st.columns([1.3, 5])
    with back_col:
        if st.button("← Back to website", key="auth_back"):
            close_account_pages()
            st.rerun()

    try:
        get_supabase_client()
    except Exception as exc:
        st.error(str(exc))
        st.caption("Add your Supabase settings to `.streamlit/secrets.toml`, and run `supabase/schema.sql` in Supabase.")
        return

    left, right = st.columns([1.08, 0.92], gap="large", vertical_alignment="center")
    with left:
        st.markdown(ADMIN_PANEL if is_admin_page else USER_PANEL, unsafe_allow_html=True)

    with right:
        with st.container(border=True):
            notice = st.session_state.pop("auth_notice", None)
            if notice:
                st.info(notice)

            if is_admin_page:
                st.markdown("### Administrator sign in")
                st.caption("Use the account that was given administrator access.")
                _render_login_form(admin_only=True)
            else:
                st.session_state.setdefault("auth_mode", "Sign in")
                creating = st.session_state.auth_mode == "Create account"
                st.markdown("### Create your account" if creating else "### Welcome back")
                st.caption(
                    "Set up your study workspace." if creating else "Sign in to continue to your workspace."
                )
                st.segmented_control(
                    "Account access",
                    options=["Sign in", "Create account"],
                    key="auth_mode",
                    label_visibility="collapsed",
                )
                _render_oauth_buttons()
                if creating:
                    _render_register_form()
                else:
                    _render_login_form()

            st.markdown(
                "<div class='auth-security-note'>Your password is securely managed by Supabase Auth.</div>",
                unsafe_allow_html=True,
            )

        if is_admin_page:
            if st.button("Student or faculty? Sign in here", key="to_user_portal", type="tertiary"):
                open_auth_page()
                st.rerun()
        elif st.button("Administrator sign in", key="to_admin_portal", type="tertiary"):
            open_auth_page(portal="admin")
            st.rerun()
