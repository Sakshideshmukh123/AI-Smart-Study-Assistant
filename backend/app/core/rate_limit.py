"""Limits expensive AI requests for each user.

The counts live in this process. Behind several workers, use a shared store such as Redis instead.
"""

import time
from collections import defaultdict, deque
from threading import Lock
from uuid import UUID

from fastapi import Request

from backend.app.core.errors import ApiError

WINDOW = 600  # seconds


class RateLimiter:
    def __init__(self, limit: int, window: int = WINDOW):
        self.limit, self.window = limit, window
        self._calls: dict[UUID, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, user_id: UUID) -> None:
        with self._lock:
            calls, now = self._calls[user_id], time.monotonic()
            while calls and now - calls[0] > self.window:
                calls.popleft()
            if len(calls) >= self.limit:
                minutes = max(1, round((self.window - (now - calls[0])) / 60))
                raise ApiError(429, "too_many_requests", f"You have used AI features a lot. Try again in about {minutes} min.")
            calls.append(now)


def limit_ai(request: Request, user_id: UUID) -> None:
    """Count one AI request. Without a Gemini key nothing is sent, so nothing is counted."""
    if request.app.state.settings.gemini_api_key:
        request.app.state.ai_limiter.check(user_id)
