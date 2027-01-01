"""Shared handling of Gemini for the API services."""

import logging
from contextlib import contextmanager

from backend.app.core.errors import ApiError
from services.gemini_service import GeminiError, GeminiService

logger = logging.getLogger(__name__)


def connect_gemini(api_key: str) -> GeminiService:
    gemini = GeminiService(api_key)
    if not gemini.is_connected:
        raise ApiError(503, "ai_not_configured", "This needs Gemini. Set GEMINI_API_KEY for the API and restart it.")
    return gemini


@contextmanager
def reporting_ai_errors():
    try:
        yield
    except GeminiError as exc:
        logger.warning("Gemini request failed: %s", exc)
        raise ApiError(502, "ai_failed", str(exc)[:300]) from exc
