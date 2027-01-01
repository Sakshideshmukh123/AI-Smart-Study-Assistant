"""
Google Gemini AI service client with fast response routing and fallback support.
"""

import os
from typing import Generator

try:
    from google import genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


# Tried in order until one of them answers.
# The first one answers in a few seconds. gemini-2.5-flash is closed to new Google accounts.
TEXT_MODELS = ["gemini-3.5-flash-lite", "gemini-4-hydrogen", "gemini-3.8-flash"]
AGENT_MODELS = ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.5-flash-lite"]
TIMEOUT = 45_000  # milliseconds for one model, so that a slow one is given up


class GeminiError(RuntimeError):
    """Gemini could not produce a result. Never show or save this as generated content."""


class GeminiService:
    """Manages Gemini client initialization, prompt routing, and streaming."""

    def __init__(self, api_key: str = ""):
        self.api_key = api_key.strip() or os.environ.get("GEMINI_API_KEY", "")
        self._client = None
        if self.api_key and GEMINI_AVAILABLE:
            try:
                self._client = genai.Client(api_key=self.api_key, http_options={"timeout": TIMEOUT, "retry_options": {"attempts": 1}})
            except Exception:
                self._client = None

    @property
    def is_connected(self) -> bool:
        return self._client is not None

    def ask(self, prompt: str, system: str = "") -> str:
        """
        Fast synchronous generation with automatic model fallback.

        Raises GeminiError if no model returns text.
        """
        if not self.is_connected:
            raise GeminiError("Add a Gemini API key to use AI features.")

        last_error = None

        for m in TEXT_MODELS:
            try:
                kwargs = {
                    "model": m,
                    "input": prompt,
                    "store": False
                }
                if system:
                    kwargs["system_instruction"] = system
                response = self._client.interactions.create(**kwargs)
                if response.output_text:
                    return response.output_text
                last_error = "the model returned an empty reply"
            except Exception as e:
                last_error = e
                continue

        raise GeminiError(f"Gemini could not complete the request: {last_error}")

    def ask_stream(self, prompt: str, system: str = "") -> Generator[str, None, None]:
        """
        High-speed streaming generator for live typing effect.
        """
        if not self.is_connected:
            raise GeminiError("Add a Gemini API key to use AI features.")

        last_error = None
        started = False
        full_prompt = f"System: {system}\n\nTask: {prompt}" if system else prompt

        for m in TEXT_MODELS:
            try:
                stream = self._client.models.generate_content_stream(
                    model=m,
                    contents=full_prompt
                )
                for chunk in stream:
                    if chunk.text:
                        started = True
                        yield chunk.text
                if started:
                    return
                last_error = "the model returned an empty reply"
            except Exception as e:
                last_error = e
                if started:
                    break  # Another model would repeat the text already sent.

        raise GeminiError(f"Gemini could not complete the request: {last_error}")
