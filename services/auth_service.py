"""Supabase-backed authentication, profile and admin helpers.

Roles are decided by the database (see supabase/schema.sql), never by this app:
sign-up only records a *requested* role, and Row Level Security allows role
changes only when the caller is an active Admin.
"""

import base64
import hashlib
import secrets
import time
from urllib.parse import urlencode

import streamlit as st


STUDENT = "Student"
FACULTY = "Faculty"
HOD = "Department / HOD"
ADMIN = "Admin"
ALL_ROLES = [STUDENT, FACULTY, HOD, ADMIN]
STAFF_ROLES = [FACULTY, HOD, ADMIN]

PROFILE_FIELDS = "id, email, full_name, role, requested_role, is_active, created_at"
REFRESH_SECONDS = 300
OAUTH_ATTEMPT_SECONDS = 3600
MAX_OAUTH_ATTEMPTS = 1000
# Supabase provider id -> name shown to users.
OAUTH_PROVIDERS = {"google": "Google", "linkedin_oidc": "LinkedIn"}


class AuthConfigurationError(RuntimeError):
    """Raised when Supabase credentials or database objects are missing."""


class AccessDeniedError(RuntimeError):
    """Raised when an authenticated user may not use the app or an area of it."""


def get_supabase_client():
    """Create a Supabase client from Streamlit secrets."""
    try:
        url = st.secrets.get("SUPABASE_URL", "")
        key = st.secrets.get("SUPABASE_KEY", "")
    except Exception:
        url, key = "", ""

    if not url or not key:
        raise AuthConfigurationError(
            "Supabase is not configured. Add SUPABASE_URL and SUPABASE_KEY to .streamlit/secrets.toml."
        )
    try:
        from supabase import ClientOptions, create_client
    except ImportError as exc:
        raise AuthConfigurationError(
            "The Supabase Python package is missing. Run `python -m pip install -r requirements.txt`."
        ) from exc
    # Tokens live in st.session_state. A background refresh would rotate the
    # refresh token without updating our copy, so it must stay off.
    return create_client(url, key, ClientOptions(auto_refresh_token=False, persist_session=False))


def describe_error(exc: Exception) -> str:
    """Turn a Supabase or network error into a message suitable for the page."""
    if isinstance(exc, (AuthConfigurationError, AccessDeniedError)):
        return str(exc)

    code = str(getattr(exc, "code", "") or "")
    messages = {
        "invalid_credentials": "Incorrect email or password.",
        "email_not_confirmed": "Confirm your email address first. Check your inbox for the confirmation link.",
        "user_already_exists": "An account with this email already exists. Sign in instead.",
        "email_exists": "An account with this email already exists. Sign in instead.",
        "weak_password": "That password is too weak. Use a longer one with a mix of characters.",
        "email_address_invalid": "Enter a valid email address.",
        "validation_failed": "Check the email address and password, then try again.",
        "email_address_not_authorized": (
            "Supabase cannot email this address yet. Set up custom SMTP in Supabase, or turn off Confirm email for local tests."
        ),
        "over_email_send_rate_limit": "Too many confirmation emails were requested. Try again later.",
        "over_request_rate_limit": "Too many attempts. Wait a few minutes and try again.",
        "signup_disabled": "New registrations are currently turned off.",
        "user_banned": "This account has been suspended. Contact your administrator.",
    }
    if code in messages:
        return messages[code]
    # Missing table, missing column, or missing permission.
    if code in {"PGRST202", "PGRST205", "PGRST204", "42P01", "42703", "42501"}:
        return "The database needs an update. Run the latest supabase/schema.sql in the Supabase SQL Editor."

    import httpx

    if isinstance(exc, httpx.HTTPError) or type(exc).__name__ == "AuthRetryableError":
        return "Could not reach Supabase. Check your connection and try again."
    return "Something went wrong. Please try again."


def _load_profile(client, user_id: str) -> dict:
    """Read the signed-in user's profile and reject suspended accounts."""
    rows = client.table("profiles").select("*").eq("id", user_id).limit(1).execute().data
    if not rows:
        raise AuthConfigurationError(
            "Your account has no profile. Ask an administrator to run supabase/schema.sql again."
        )
    if not rows[0]["is_active"]:
        raise AccessDeniedError("This account has been suspended. Contact your administrator.")
    return rows[0]


def _session_client(user: dict):
    """Return a client acting as `user`, saving new tokens if they were renewed."""
    client = get_supabase_client()
    response = client.auth.set_session(user["access_token"], user["refresh_token"])
    if response.session is None:
        raise AccessDeniedError("Your session has expired. Please sign in again.")
    user["access_token"] = response.session.access_token
    user["refresh_token"] = response.session.refresh_token
    return client


def register_user(full_name: str, email: str, password: str, requested_role: str):
    """Register with Supabase Auth. A database trigger creates the profile."""
    metadata = {"full_name": full_name.strip()}
    if requested_role != STUDENT:
        metadata["requested_role"] = requested_role
    return get_supabase_client().auth.sign_up(
        {
            "email": email.strip().lower(),
            "password": password,
            "options": {"data": metadata},
        }
    )


def sign_in_user(email: str, password: str, admin_only: bool = False) -> dict:
    """Sign in and return the session user. Discards the session if access is denied."""
    client = get_supabase_client()
    response = client.auth.sign_in_with_password(
        {"email": email.strip().lower(), "password": password}
    )
    return _build_session_user(client, response, admin_only)


def _build_session_user(client, response, admin_only: bool = False) -> dict:
    """Check the profile behind a new Supabase session and return the session user."""
    if response.user is None or response.session is None:
        raise AccessDeniedError("Sign in did not return an active session.")

    try:
        profile = _load_profile(client, response.user.id)
        if admin_only and profile["role"] != ADMIN:
            raise AccessDeniedError("This account does not have administrator access.")
    except Exception:
        try:
            client.auth.sign_out({"scope": "local"})
        except Exception:
            pass
        raise

    return {
        **profile,
        "email": response.user.email,
        "access_token": response.session.access_token,
        "refresh_token": response.session.refresh_token,
        "checked_at": time.time(),
    }


@st.cache_resource
def _oauth_attempts() -> dict:
    """Started Google and LinkedIn sign-ins, shared by all sessions.

    Returning from the provider opens a new Streamlit session, so the PKCE verifier
    cannot be kept in st.session_state.
    """
    return {}


def _browser_id() -> str:
    """Token from Streamlit's XSRF cookie, used to recognise the browser that started a sign-in.

    The cookie is "2|mask|masked token|timestamp". The mask changes on every page
    load, so the token has to be unmasked before it can be compared.
    """
    try:
        _, mask, masked, _ = st.context.cookies.get("_streamlit_xsrf", "").split("|")
        mask_bytes = bytes.fromhex(mask)
        return bytes(b ^ mask_bytes[i % len(mask_bytes)] for i, b in enumerate(bytes.fromhex(masked))).hex()
    except (ValueError, ZeroDivisionError):
        return ""


@st.cache_data(ttl=60, show_spinner=False)
def _fetch_enabled_providers(url: str, key: str) -> list[str]:
    import httpx

    response = httpx.get(f"{url.rstrip('/')}/auth/v1/settings", headers={"apikey": key}, timeout=5)
    response.raise_for_status()
    external = response.json().get("external", {})
    return [provider for provider in OAUTH_PROVIDERS if external.get(provider)]


def enabled_oauth_providers() -> list[str]:
    """Providers switched on in Supabase. Empty if that cannot be checked right now."""
    try:
        return _fetch_enabled_providers(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
    except Exception:
        return []


def start_oauth_sign_in(provider: str) -> str:
    """Record a sign-in attempt and return the address that sends the user to the provider."""
    attempts = _oauth_attempts()
    now = time.time()
    for key, attempt in list(attempts.items()):
        if now - attempt["created"] > OAUTH_ATTEMPT_SECONDS:
            attempts.pop(key, None)
    while len(attempts) >= MAX_OAUTH_ATTEMPTS:
        attempts.pop(next(iter(attempts)), None)

    attempt_id = secrets.token_urlsafe(24)
    verifier = secrets.token_urlsafe(64)
    attempts[attempt_id] = {"verifier": verifier, "browser": _browser_id(), "created": now}

    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    app_url = st.secrets.get("APP_URL", "http://localhost:8501").rstrip("/")
    query = urlencode(
        {
            "provider": provider,
            "redirect_to": f"{app_url}/?oauth={attempt_id}",
            "code_challenge": challenge,
            "code_challenge_method": "s256",
        }
    )
    return f"{st.secrets['SUPABASE_URL'].rstrip('/')}/auth/v1/authorize?{query}"


def finish_oauth_sign_in(attempt_id: str, code: str) -> dict:
    """Exchange the returned code for a session. Each attempt works once."""
    attempt = _oauth_attempts().pop(attempt_id, None)
    if (
        attempt is None
        or time.time() - attempt["created"] > OAUTH_ATTEMPT_SECONDS
        # A link started in another browser could sign this visitor in to someone else's account.
        or not attempt["browser"]
        or attempt["browser"] != _browser_id()
    ):
        raise AccessDeniedError("This sign-in has expired. Please try again.")

    client = get_supabase_client()
    response = client.auth.exchange_code_for_session(
        {"auth_code": code, "code_verifier": attempt["verifier"]}
    )
    return _build_session_user(client, response)


def refresh_user(user: dict) -> bool:
    """Periodically re-read role and status. Returns False if the session has ended."""
    if time.time() - user.get("checked_at", 0) < REFRESH_SECONDS:
        return True

    from supabase import AuthApiError

    try:
        user.update(_load_profile(_session_client(user), user["id"]))
    except (AuthApiError, AccessDeniedError) as exc:
        # Rate limiting and server errors do not mean the session is invalid.
        status = getattr(exc, "status", 401)
        if status == 429 or status >= 500:
            return True
        return False
    except Exception:
        return True  # Temporary failure: keep the session and retry on the next run.
    user["checked_at"] = time.time()
    return True


def update_my_profile(user: dict, full_name: str, institution: str, course: str, study_year: str) -> None:
    """Save the user's own details through a database function that cannot change access."""
    details = {
        "full_name": full_name.strip(),
        "institution": institution.strip() or None,
        "course": course.strip() or None,
        "study_year": study_year.strip() or None,
    }
    _session_client(user).rpc(
        "update_my_profile", {f"new_{key}": value for key, value in details.items()}
    ).execute()
    user.update(details)


def sign_out_user(user: dict) -> None:
    """End this Supabase session without signing out the user's other devices."""
    _session_client(user).auth.sign_out({"scope": "local"})


def list_profiles(admin: dict) -> list[dict]:
    """Return all profiles, newest first. RLS returns only own row to non-admins."""
    return (
        _session_client(admin)
        .table("profiles")
        .select(PROFILE_FIELDS)
        .order("created_at", desc=True)
        .execute()
        .data
    )


def update_profile_access(admin: dict, user_id: str, **changes) -> None:
    """Change role, requested_role or is_active for another user."""
    rows = _session_client(admin).table("profiles").update(changes).eq("id", user_id).execute().data
    if not rows:
        raise AccessDeniedError("The change was not allowed. You may no longer be an administrator.")
