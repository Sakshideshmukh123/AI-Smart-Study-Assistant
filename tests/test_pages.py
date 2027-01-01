"""Baseline for the Streamlit pages and who can open them."""

import pytest

from services import auth_service

PUBLIC_PAGES = ["Home", "Library", "PYQ Trends", "Answers", "Planner", "AI Agent"]


@pytest.mark.parametrize("page", PUBLIC_PAGES)
def test_public_pages_open_when_empty(open_page, page):
    assert open_page(page).session_state["active_view"] == page


@pytest.mark.parametrize("page", PUBLIC_PAGES)
def test_public_pages_open_with_documents(open_page, documents, page):
    assert open_page(page, documents=documents).session_state["active_view"] == page


def test_faculty_hub_asks_visitors_to_sign_in(open_page):
    app = open_page("Faculty")
    assert app.session_state["show_auth_page"] and app.session_state["active_view"] == "Home"


@pytest.mark.parametrize("role, faculty, admin", [
    ("Student", False, False), ("Faculty", True, False), ("Department / HOD", True, False), ("Admin", True, True),
])
def test_menu_follows_role(open_page, make_user, monkeypatch, documents, role, faculty, admin):
    from views import admin_view
    monkeypatch.setattr(admin_view, "list_profiles", lambda user: [make_user(role)])
    for page, allowed in (("Faculty", faculty), ("Admin", admin)):
        app = open_page(page, user=make_user(role), documents=documents)
        assert (app.session_state["active_view"] == page) is allowed


def test_profile_page_opens(open_page, make_user):
    app = open_page("Home", user=make_user())
    app.button(key="open_profile").click().run()
    assert not app.exception and app.session_state["show_profile_page"]


def test_admin_sign_in_rejects_other_roles(monkeypatch, make_user):
    from types import SimpleNamespace as NS

    query = NS(execute=lambda: NS(data=[make_user("Student")]))
    for name in ("select", "eq", "limit"):
        setattr(query, name, lambda *args: query)
    signed_out = []
    auth = NS(
        sign_in_with_password=lambda data: NS(user=NS(id="u1", email="user@example.com"), session=NS(access_token="a", refresh_token="r")),
        sign_out=lambda options: signed_out.append(options),
    )
    monkeypatch.setattr(auth_service, "get_supabase_client", lambda: NS(auth=auth, table=lambda name: query))
    assert auth_service.sign_in_user("user@example.com", "password")["role"] == "Student"
    with pytest.raises(auth_service.AccessDeniedError):
        auth_service.sign_in_user("user@example.com", "password", admin_only=True)
    assert signed_out
