"""API tests: sign-in checks, privacy between users, upload limits and question analysis.

Tokens are signed with a throwaway key and verified by the real code. Only the two
Supabase network calls (public key and profile) are replaced.
"""

import os
import shutil
import time
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from backend.app.core import security
from backend.app.core.config import Settings
from backend.app.core.database import Base, build_engine, migrate
from backend.app.main import create_app
from tests.conftest import ROOT, SAMPLES

URL = "https://example.supabase.co"
KEY = ec.generate_private_key(ec.SECP256R1())
ALICE, BOB = str(uuid4()), str(uuid4())
PAPER = ROOT / "sample_data" / SAMPLES["PYQ Papers"][0]


def auth(user=ALICE, key=KEY, **changes):
    claims = {"sub": user, "email": "a@example.com", "aud": "authenticated", "iss": f"{URL}/auth/v1",
              "exp": time.time() + 600, "user_metadata": {"role": "Admin"}, **changes}
    return {"Authorization": f"Bearer {jwt.encode(claims, key, algorithm='ES256')}"}


@pytest.fixture
def profiles():
    return {user: {"role": "Student", "is_active": True} for user in (ALICE, BOB)}


@pytest.fixture(scope="session")
def migrated_database(tmp_path_factory):
    """An empty database with every migration applied. Tests copy it, which is much faster than migrating each time."""
    path = tmp_path_factory.mktemp("database") / "empty.db"
    engine = build_engine(f"sqlite:///{path}")
    migrate(engine)
    engine.dispose()
    return path


def clear_postgres(database_url):
    engine = build_engine(database_url)
    migrate(engine)
    with engine.begin() as connection:
        connection.exec_driver_sql("truncate " + ", ".join(t.name for t in Base.metadata.sorted_tables) + " cascade")
    engine.dispose()


@pytest.fixture
def client(tmp_path, monkeypatch, profiles, migrated_database):
    database_url = os.environ.get("TEST_DATABASE_URL")  # An empty PostgreSQL database that the tests may clear.
    if database_url:
        clear_postgres(database_url)
    else:
        shutil.copy(migrated_database, tmp_path / "test.db")
        database_url = f"sqlite:///{tmp_path / 'test.db'}"
    monkeypatch.setattr(security, "signing_key", lambda token, url: KEY.public_key())
    monkeypatch.setattr(security, "load_profile", lambda user_id, token, settings: profiles.get(str(user_id)))
    settings = Settings(supabase_url=URL, supabase_key="test", database_url=database_url, upload_dir=tmp_path / "uploads",
                        max_upload_mb=1, max_pdf_pages=5, gemini_api_key="", dev_preview=False)
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def upload(client, user=ALICE, content=None, name="paper.pdf", category="pyq"):
    return client.post("/api/v1/documents", headers=auth(user), data={"category": category},
                       files={"file": (name, PAPER.read_bytes() if content is None else content, "application/pdf")})


def blank_pdf(pages):
    from io import BytesIO
    from pypdf import PdfWriter

    writer, buffer = PdfWriter(), BytesIO()
    for _ in range(pages):
        writer.add_blank_page(100, 100)
    writer.write(buffer)
    return buffer.getvalue()


def test_health_is_public(client):
    assert client.get("/api/v1/health").json() == {"status": "ok"}


@pytest.mark.parametrize("method, path", [
    ("GET", "/me"), ("GET", "/documents"), ("POST", "/documents"), ("GET", f"/documents/{uuid4()}"),
    ("DELETE", f"/documents/{uuid4()}"), ("GET", "/analysis/questions"),
])
def test_everything_else_needs_sign_in(client, method, path):
    kwargs = {"data": {"category": "pyq"}, "files": {"file": ("a.pdf", b"%PDF-")}} if method == "POST" else {}
    assert client.request(method, f"/api/v1{path}", **kwargs).status_code == 401


@pytest.mark.parametrize("headers", [
    auth(exp=time.time() - 10), auth(aud="other"), auth(iss="https://evil.example/auth/v1"), auth(sub="not-a-uuid"),
    auth(key=ec.generate_private_key(ec.SECP256R1())), {"Authorization": "Bearer nonsense"},
    {"Authorization": "Bearer " + jwt.encode({"sub": ALICE}, None, algorithm="none")},
], ids=["expired", "audience", "issuer", "subject", "forged", "nonsense", "unsigned"])
def test_bad_tokens_are_rejected(client, headers):
    response = client.get("/api/v1/me", headers=headers)
    assert response.status_code == 401 and response.json()["error"]["code"] == "invalid_token"


def test_role_comes_from_the_database_not_the_token(client):
    assert client.get("/api/v1/me", headers=auth()).json()["role"] == "Student"


def test_suspended_and_unknown_accounts_are_blocked(client, profiles):
    profiles[ALICE]["is_active"] = False
    del profiles[BOB]
    assert [client.get("/api/v1/me", headers=auth(user)).status_code for user in (ALICE, BOB)] == [403, 403]


def test_users_cannot_reach_each_others_documents(client):
    document = upload(client).json()
    path = f"/api/v1/documents/{document['id']}"
    assert client.get("/api/v1/documents", headers=auth(BOB)).json() == []
    assert client.get(path, headers=auth(BOB)).status_code == 404
    assert client.delete(path, headers=auth(BOB)).status_code == 404
    assert client.get("/api/v1/analysis/questions", headers=auth(BOB)).json()["total_papers"] == 0
    assert "K-Means" in client.get(path, headers=auth()).json()["text"]


def test_upload_list_filter_and_delete(client):
    document = upload(client, name="..\\secret/Paper 2022.pdf").json()
    assert document["filename"] == "Paper 2022.pdf" and document["created_at"].endswith("Z")
    assert len(client.get("/api/v1/documents?category=pyq", headers=auth()).json()) == 1
    assert client.get("/api/v1/documents?category=notes", headers=auth()).json() == []
    path = f"/api/v1/documents/{document['id']}"
    assert client.delete(path, headers=auth()).status_code == 204
    assert client.get(path, headers=auth()).status_code == 404


@pytest.mark.parametrize("content, status, code", [
    (b"hello", 415, "not_a_pdf"), (b"%PDF-1.4 broken", 422, "unreadable_pdf"),
    (blank_pdf(1), 422, "no_text"), (blank_pdf(6), 413, "too_many_pages"), (b"%PDF-" + b"0" * 1_200_000, 413, "too_large"),
], ids=["not-pdf", "damaged", "scanned", "long", "large"])
def test_bad_uploads_are_refused(client, content, status, code):
    response = upload(client, content=content)
    assert (response.status_code, response.json()["error"]["code"]) == (status, code)
    assert client.get("/api/v1/documents", headers=auth()).json() == []


def test_size_limit_without_a_content_length(client):
    def stream():
        yield b'--x\r\nContent-Disposition: form-data; name="file"; filename="a.pdf"\r\n\r\n'
        for _ in range(20):
            yield b"0" * 100_000

    headers = {**auth(), "Content-Type": "multipart/form-data; boundary=x"}
    assert client.post("/api/v1/documents", headers=headers, content=stream()).status_code == 413


def test_invalid_category_uses_the_common_error_format(client):
    response = upload(client, category="other")
    assert response.status_code == 422 and response.json()["error"]["code"] == "invalid_request"


def test_analysis_counts_papers_even_with_equal_names(client):
    upload(client), upload(client)
    result = client.get("/api/v1/analysis/questions?min_papers=2", headers=auth()).json()
    assert result["total_papers"] == 2 and len(result["questions"]) == 6
    assert all(q["paper_count"] == 2 and len(q["papers"]) == 2 for q in result["questions"])


def test_missing_settings_are_reported(tmp_path):
    settings = Settings(supabase_url="", supabase_key="", gemini_api_key="", database_url=f"sqlite:///{tmp_path / 'x.db'}")
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/me", headers=auth()).status_code == 503


class FakeSupabase:
    """Answers like Supabase. `old` means a table without the study details."""

    def __init__(self, old=False):
        self.old, self.status, self.broken, self.asked = old, 200, 0, []
        self.profile = {"role": "Student", "is_active": True, "full_name": "Asha"}

    def get(self, url, params, headers):
        self.asked.append(params["select"])
        if self.broken:
            self.broken -= 1
            raise security.httpx.ReadTimeout("slow")
        missing = self.old and "institution" in params["select"]
        status = 400 if missing else self.status
        return security.httpx.Response(status, json=[self.profile] if status == 200 else {}, request=security.httpx.Request("GET", url))


@pytest.fixture
def supabase():
    fake, reader = FakeSupabase(), security.ProfileReader()
    reader._client = fake
    settings, user = Settings(supabase_url=URL, supabase_key="k", gemini_api_key=""), uuid4()
    fake.reader, fake.user = reader, user
    fake.read = lambda who=user: reader.read(who, "token", settings)
    return fake


def test_an_older_profiles_table_still_allows_sign_in(supabase):
    supabase.old = True
    assert supabase.read()["full_name"] == "Asha" and supabase.read(uuid4())["role"] == "Student"
    assert [("institution" in c) for c in supabase.asked] == [True, False, False]  # The missing columns are asked for once.


def test_requests_of_one_page_share_a_profile_check(supabase, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as pool:
        assert all(p["role"] == "Student" for p in pool.map(lambda _: supabase.read(), range(16)))
    assert len(supabase.asked) == 1
    supabase.read(uuid4())
    assert len(supabase.asked) == 2  # Another person is always checked separately.
    now = time.monotonic()
    monkeypatch.setattr(security.time, "monotonic", lambda: now + security.KEEP + 1)
    supabase.profile = {**supabase.profile, "is_active": False}
    assert supabase.read()["is_active"] is False  # A suspension is noticed after the short wait, and is not reused.
    supabase.read()
    assert len(supabase.asked) == 4


def test_a_slow_answer_is_tried_again_and_failures_let_nobody_in(supabase):
    supabase.broken = 1
    assert supabase.read()["role"] == "Student"
    supabase.reader.forget(supabase.user)
    supabase.broken = 2
    with pytest.raises(security.ApiError):
        supabase.read()
    for supabase.status in (401, 500):
        with pytest.raises(security.ApiError):
            supabase.read()
