"""Checks Supabase sign-in tokens and loads the user's role from the database."""

import logging
import time
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from threading import Lock
from uuid import UUID

import httpx
import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.core.config import Settings
from backend.app.core.errors import ApiError

logger = logging.getLogger(__name__)
ACCESS = "role,is_active,full_name"
DETAILS = ",institution,course,study_year"
KEEP = 60  # Seconds a checked profile is reused. A changed role or a suspended account takes effect within this time.
bearer = HTTPBearer(auto_error=False, description="Supabase access token")


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    email: str
    role: str
    full_name: str = ""
    institution: str = ""
    course: str = ""
    study_year: str = ""


# One shared local account for DEV_PREVIEW. main.py refuses this mode with a shared database.
PREVIEW_USER = CurrentUser(id=UUID(int=0), email="preview@localhost", role="Preview")
LOOPBACK = {"127.0.0.1", "::1"}


@lru_cache
def _key_client(supabase_url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"{supabase_url}/auth/v1/.well-known/jwks.json", timeout=5)


def signing_key(token: str, supabase_url: str):
    """Find the public key that matches the token."""
    return _key_client(supabase_url).get_signing_key_from_jwt(token).key


def verify_token(token: str, supabase_url: str) -> dict:
    """Return the token's claims, or raise a 401 error."""
    try:
        return jwt.decode(
            token,
            signing_key(token, supabase_url),
            algorithms=["ES256", "RS256"],
            audience="authenticated",
            issuer=f"{supabase_url}/auth/v1",
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWKClientConnectionError as exc:
        raise ApiError(503, "auth_unavailable", "Sign-in could not be checked. Try again.") from exc
    except jwt.PyJWTError as exc:
        raise ApiError(401, "invalid_token", "Your session is invalid or has expired. Sign in again.") from exc


class ProfileReader:
    """Reads profiles from Supabase. A page sends many requests at once, so they share one check."""

    def __init__(self):
        self._client = httpx.Client(timeout=10)
        self._saved: dict[UUID, tuple[float, dict]] = {}
        self._locks: dict[UUID, Lock] = defaultdict(Lock)
        self._basic_until = 0.0  # Until then, ask only for the columns that an older table has.

    def forget(self, user_id: UUID) -> None:
        self._saved.pop(user_id, None)

    def read(self, user_id: UUID, token: str, settings: Settings) -> dict | None:
        with self._locks[user_id]:
            at, profile = self._saved.get(user_id, (0.0, None))
            if profile and time.monotonic() - at < KEEP:
                return profile
            profile = self._fetch(user_id, token, settings)
            if profile and profile["is_active"]:
                if len(self._saved) > 5000:
                    self._saved.clear()
                self._saved[user_id] = (time.monotonic(), profile)
            else:
                self.forget(user_id)
            return profile

    def _get(self, columns: str, user_id: UUID, token: str, settings: Settings) -> httpx.Response:
        for attempt in (1, 2):
            try:
                return self._client.get(
                    f"{settings.supabase_url.rstrip('/')}/rest/v1/profiles", params={"id": f"eq.{user_id}", "select": columns},
                    headers={"apikey": settings.supabase_key, "Authorization": f"Bearer {token}"},
                )
            except httpx.TransportError:
                if attempt == 2:
                    raise

    def _fetch(self, user_id: UUID, token: str, settings: Settings) -> dict | None:
        try:
            basic = time.monotonic() < self._basic_until
            response = self._get(ACCESS if basic else ACCESS + DETAILS, user_id, token, settings)
            if response.status_code == 400 and not basic:  # A table from an older supabase/schema.sql has no study details.
                logger.warning("The profiles table is out of date. Run supabase/schema.sql in the Supabase SQL Editor.")
                self._basic_until = time.monotonic() + 600
                response = self._get(ACCESS, user_id, token, settings)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.warning("Reading a profile failed: %s", type(exc).__name__)
            raise ApiError(503, "auth_unavailable", "Your account could not be checked. Try again.") from exc
        rows = response.json()
        return rows[0] if rows else None


reader = ProfileReader()


def load_profile(user_id: UUID, token: str, settings: Settings) -> dict | None:
    """Read role and status as the user, so Supabase's own access rules still apply."""
    return reader.read(user_id, token, settings)


def get_current_user(
    request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)
) -> CurrentUser:
    settings: Settings = request.app.state.settings
    if settings.dev_preview and credentials is None and request.client and request.client.host in LOOPBACK:
        return PREVIEW_USER
    if not settings.supabase_url or not settings.supabase_key:
        raise ApiError(503, "auth_not_configured", "Set SUPABASE_URL and SUPABASE_KEY.")
    if credentials is None:
        raise ApiError(401, "not_signed_in", "Sign in to continue.")

    claims = verify_token(credentials.credentials, settings.supabase_url.rstrip("/"))
    try:
        user_id = UUID(claims["sub"])
    except ValueError as exc:
        raise ApiError(401, "invalid_token", "Your session is invalid. Sign in again.") from exc

    # The role comes from the database. Token metadata can be edited by the user.
    if request.url.path.endswith("/me"):
        reader.forget(user_id)  # Asked at sign-in and after a profile change, so it must be fresh.
    profile = load_profile(user_id, credentials.credentials, settings)
    if not profile or not profile["is_active"]:
        raise ApiError(403, "account_inactive", "This account is not active.")
    details = {name: profile.get(name) or "" for name in ("full_name", "institution", "course", "study_year")}
    return CurrentUser(id=user_id, email=claims.get("email", ""), role=profile["role"], **details)


def get_student(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """Only students have a private learning workspace."""
    if user.role not in ("Student", PREVIEW_USER.role):
        raise ApiError(403, "students_only", "This workspace is for students.")
    return user
