"""Checks Supabase sign-in tokens and loads the user's role from the database."""

from dataclasses import dataclass
from functools import lru_cache
from uuid import UUID

import httpx
import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.core.config import Settings
from backend.app.core.errors import ApiError

bearer = HTTPBearer(auto_error=False, description="Supabase access token")


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    email: str
    role: str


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


def load_profile(user_id: UUID, token: str, settings: Settings) -> dict | None:
    """Read role and status as the user, so Supabase's own access rules still apply."""
    try:
        response = httpx.get(
            f"{settings.supabase_url.rstrip('/')}/rest/v1/profiles",
            params={"id": f"eq.{user_id}", "select": "role,is_active"},
            headers={"apikey": settings.supabase_key, "Authorization": f"Bearer {token}"},
            timeout=5,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise ApiError(503, "auth_unavailable", "Your account could not be checked. Try again.") from exc
    rows = response.json()
    return rows[0] if rows else None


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
    profile = load_profile(user_id, credentials.credentials, settings)
    if not profile or not profile["is_active"]:
        raise ApiError(403, "account_inactive", "This account is not active.")
    return CurrentUser(id=user_id, email=claims.get("email", ""), role=profile["role"])
