"""Health check for monitoring."""

import jwt
from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.core.database import get_session
from backend.app.core.errors import ApiError

router = APIRouter(tags=["health"])


@router.get("/health")
def health(session: Session = Depends(get_session)) -> dict[str, str]:
    try:
        session.execute(text("select 1"))
    except SQLAlchemyError as exc:
        raise ApiError(503, "database_unavailable", "The database is not reachable.") from exc
    return {"status": "ok"}


def _is_public_key(key: str) -> bool:
    """False for Supabase's secret keys, which must never reach a browser."""
    if key.startswith("sb_secret_"):
        return False
    try:
        return jwt.decode(key, options={"verify_signature": False}).get("role") == "anon"
    except jwt.PyJWTError:
        return key.startswith("sb_publishable_")


@router.get("/status")
def status(request: Request) -> dict[str, bool]:
    """What this installation can do, so the interface never offers something that cannot work."""
    settings = request.app.state.settings
    return {"ai_configured": bool(settings.gemini_api_key), "dev_preview": settings.dev_preview}


@router.get("/auth/config")
def auth_config(request: Request) -> dict[str, str] | None:
    """The public Supabase address and key the browser needs to sign in, or null when accounts are not set up."""
    settings = request.app.state.settings
    if not settings.supabase_url or not _is_public_key(settings.supabase_key):
        return None
    return {"url": settings.supabase_url.rstrip("/"), "key": settings.supabase_key}
