"""Shared fixtures. No test in this suite uses the network, Gemini or a real Supabase project."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from services import auth_service
from services.pdf_parser import extract_pdf_pages
from views import auth_view

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = {
    "Syllabus": ["Syllabus_Machine_Learning.pdf"],
    "PYQ Papers": ["PYQ_Paper_May_2022.pdf", "PYQ_Paper_Dec_2023.pdf", "PYQ_Paper_May_2024.pdf"],
    "Faculty Notes": ["Faculty_Notes_Machine_Learning.pdf"],
}


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Run from the project folder, without an API key, and block real Supabase calls."""
    monkeypatch.chdir(ROOT)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    def blocked():
        raise AssertionError("A test tried to reach Supabase")

    monkeypatch.setattr(auth_service, "get_supabase_client", blocked)
    monkeypatch.setattr(auth_view, "get_supabase_client", lambda: None)
    monkeypatch.setattr(auth_view, "enabled_oauth_providers", lambda: [])


@pytest.fixture(scope="session")
def _parsed_samples():
    parsed = {}
    for category, names in SAMPLES.items():
        parsed[category] = {}
        for name in names:
            with open(ROOT / "sample_data" / name, "rb") as handle:
                text, pages = extract_pdf_pages(handle)
            parsed[category][name] = {"text": text, "pages": pages}
    return parsed


@pytest.fixture
def documents(_parsed_samples):
    """A fresh copy of the sample library, in the shape the app keeps in session state."""
    return {category: {name: dict(doc) for name, doc in docs.items()} for category, docs in _parsed_samples.items()}


@pytest.fixture
def open_page():
    """Open a page of the app with the given session state."""

    def _open(page="Home", **state):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
        for key, value in state.items():
            app.session_state[key] = value
        app.session_state["pending_nav"] = page
        app.run()
        assert not app.exception, app.exception
        return app

    return _open


@pytest.fixture
def make_user():
    def _make(role="Student", **extra):
        import time

        return {
            "id": "u1", "email": "user@example.com", "full_name": "Test User", "role": role,
            "requested_role": None, "is_active": True, "created_at": "2027-01-01T00:00:00+00:00",
            "access_token": "a", "refresh_token": "r", "checked_at": time.time(), **extra,
        }

    return _make
