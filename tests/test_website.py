"""The API serving the built website."""

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app


def app(tmp_path, **changes):
    return create_app(Settings(**{"supabase_url": "https://x.supabase.co", "supabase_key": "k", "gemini_api_key": "", "dev_preview": False, "database_url": f"sqlite:///{tmp_path / 'w.db'}", **changes}))


def test_pages_files_and_api_share_one_address(tmp_path):
    site = tmp_path / "site"
    (site / "assets").mkdir(parents=True)
    (site / "index.html").write_text("<title>ExamPrep</title>")
    (site / "assets" / "app-1.js").write_text("1")
    (tmp_path / "secret.txt").write_text("secret")
    with TestClient(app(tmp_path, website_dir=site)) as client:
        for page in ("/", "/student/placement?round=1", "/sign-in"):
            reply = client.get(page)
            assert "ExamPrep" in reply.text and reply.headers["cache-control"] == "no-cache"
        assert "immutable" in client.get("/assets/app-1.js").headers["cache-control"]
        assert client.get("/assets/old.js").status_code == 404  # Not a page, which would break the browser.
        assert client.get("/api/v1/health").json() == {"status": "ok"}
        assert client.get("/api/v1/nothing").json()["error"]["code"] == "not_found"
        for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/..%2fsecret.txt", "/assets/..%2f..%2fsecret.txt"):
            assert "secret" not in client.get(path).text.replace("ExamPrep", "")
        for path in ("/", "/api/v1/health"):
            assert client.get(path).headers["x-frame-options"] == "DENY" and client.get(path).headers["x-content-type-options"] == "nosniff"
        assert client.get("/api/v1/me").status_code == 401


def test_a_missing_build_is_reported_at_the_start(tmp_path):
    with pytest.raises(RuntimeError, match="npm run build"):
        app(tmp_path, website_dir=tmp_path)
