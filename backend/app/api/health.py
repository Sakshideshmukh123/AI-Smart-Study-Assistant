"""Health check for monitoring."""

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


@router.get("/status")
def status(request: Request) -> dict[str, bool]:
    """What this installation can do, so the interface never offers something that cannot work."""
    settings = request.app.state.settings
    return {"ai_configured": bool(settings.gemini_api_key), "dev_preview": settings.dev_preview}
