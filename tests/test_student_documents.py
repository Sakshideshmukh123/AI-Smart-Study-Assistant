"""The knowledge library: formats, background processing, organising, privacy and deletion."""

from io import BytesIO
from uuid import uuid4

import pytest

from tests.test_api import ALICE, BOB, PAPER, auth, blank_pdf, client, migrated_database, profiles  # noqa: F401 (fixtures)

API = "/api/v1"


def add(client, content, name, user=ALICE, category="notes", **data):  # noqa: F811
    return client.post(f"{API}/documents/upload", headers=auth(user), data={"category": category, **data}, files={"file": (name, content)})


def read(client, document_id, user=ALICE):  # noqa: F811
    return client.get(f"{API}/documents/{document_id}", headers=auth(user))


def word_file(*lines):
    import docx

    document, buffer = docx.Document(), BytesIO()
    for line in lines:
        document.add_paragraph(line)
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text, table.cell(0, 1).text = "Cell one", "Cell two"
    document.save(buffer)
    return buffer.getvalue()


def stored_files(client):  # noqa: F811
    return [p for p in client.app.state.store.root.rglob("*") if p.is_file()]


@pytest.mark.parametrize("content, name, expected", [
    (PAPER.read_bytes(), "paper.pdf", "K-Means"), (word_file("Entropy measures disorder."), "n.docx", "Cell one | Cell two"),
    ("एन्ट्रॉपी and entropy".encode(), "हिंदी.txt", "एन्ट्रॉपी"), ("wide text".encode("utf-16"), "w.TXT", "wide text"),
], ids=["pdf", "docx", "unicode", "utf16"])
def test_supported_files_become_ready(client, content, name, expected):  # noqa: F811
    response = add(client, content, name)
    assert response.status_code == 202 and response.json()["status"] == "uploaded"
    document = read(client, response.json()["id"]).json()
    assert document["status"] == "ready" and expected in document["text"] and document["filename"] == name
    assert document["file_size"] == len(content)
    original = client.get(f"{API}/documents/{document['id']}/file", headers=auth())
    assert original.content == content and original.headers["content-disposition"].startswith("attachment")
    assert original.headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize("content, name, status, code", [
    (b"MZ program", "a.exe", 415, "unsupported_type"), (b"no dot", "file", 415, "unsupported_type"), (b"", "a.txt", 422, "empty_file"),
    (b"not a pdf", "a.pdf", 415, "not_a_pdf"), (b"not a zip", "a.docx", 415, "not_a_docx"), (b"\xff\xd8\xff\x00", "a.txt", 415, "not_text"),
    (b"a\x00b", "a.txt", 415, "not_text"), (b"0" * 1_200_000, "a.txt", 413, "too_large"),
])
def test_invalid_files_are_refused_and_not_kept(client, content, name, status, code):  # noqa: F811
    response = add(client, content, name)
    assert (response.status_code, response.json()["error"]["code"]) == (status, code)
    assert client.get(f"{API}/documents", headers=auth()).json() == [] and stored_files(client) == []


def test_a_failed_document_says_why_and_can_be_tried_again(client, monkeypatch):  # noqa: F811
    document_id = add(client, blank_pdf(1), "scan.pdf").json()["id"]
    failed = read(client, document_id).json()
    assert failed["status"] == "failed" and "Scanned" in failed["processing_error"]
    from backend.app.services import documents
    monkeypatch.setattr(documents, "extract", lambda *args: ("Now readable", 1))
    assert client.post(f"{API}/documents/{document_id}/process", headers=auth()).status_code == 202
    assert read(client, document_id).json()["status"] == "ready"
    assert client.post(f"{API}/documents/{document_id}/process", headers=auth()).status_code == 409


def test_failed_documents_are_not_used_for_answers(client):  # noqa: F811
    add(client, blank_pdf(1), "scan.pdf", category="pyq")
    assert client.get(f"{API}/analysis/questions", headers=auth()).json()["total_papers"] == 0


def test_file_names_cannot_leave_the_upload_folder(client):  # noqa: F811
    document = add(client, b"text", "..\\..\\/evil.txt").json()
    assert document["filename"] == "evil.txt"
    [path] = stored_files(client)
    assert path.parent.parent == client.app.state.store.root and "evil" not in path.name
    with pytest.raises(ValueError):
        client.app.state.store.path("../outside.txt")


def test_organise_search_and_page(client):  # noqa: F811
    subject = client.post(f"{API}/subjects", json={"name": "ML"}, headers=auth()).json()["id"]
    first = add(client, b"one", "100%_done.txt", subject_id=subject, folder="Week 1").json()["id"]
    second = add(client, b"two", "other.txt").json()["id"]
    patch = lambda item, body, user=ALICE: client.patch(f"{API}/documents/{item}", json=body, headers=auth(user))  # noqa: E731
    changed = patch(second, {"filename": "renamed", "tags": ["Prüfung", "prüfung", "b"], "is_favorite": True, "folder": "Week 2"}).json()
    assert changed["filename"] == "renamed.txt" and changed["tags"] == ["prüfung", "b"]
    names = lambda query: [d["filename"] for d in client.get(f"{API}/documents?{query}", headers=auth()).json()]  # noqa: E731
    assert names(f"subject_id={subject}") == names("folder=Week 1") == names("q=100%25_") == ["100%_done.txt"]
    assert names("tag=prüfung") == names("favorite=true") == ["renamed.txt"] and names("q=%25x") == []
    read(client, first)
    assert names("sort=recent")[0] == "100%_done.txt"
    page = client.get(f"{API}/documents?limit=1&offset=1&sort=name", headers=auth())
    assert page.headers["x-total-count"] == "2" and len(page.json()) == 1
    assert patch(second, {"filename": None}).status_code == 422 and patch(second, {"storage_key": "x"}).status_code == 422
    assert patch(second, {"subject_id": str(uuid4())}).status_code == 404
    bobs = client.post(f"{API}/subjects", json={"name": "B"}, headers=auth(BOB)).json()["id"]
    assert patch(second, {"subject_id": bobs}).status_code == 404 and add(client, b"x", "x.txt", subject_id=bobs).status_code == 404


def test_deleting_removes_the_text_the_file_and_the_bookmark(client):  # noqa: F811
    document_id = add(client, b"secret", "a.txt").json()["id"]
    note = client.post(f"{API}/notes", json={"title": "N", "source_document_id": document_id}, headers=auth()).json()
    client.post(f"{API}/bookmarks", json={"resource_type": "document", "resource_id": document_id}, headers=auth())
    assert client.delete(f"{API}/documents/{document_id}", headers=auth()).status_code == 204
    assert read(client, document_id).status_code == 404 and stored_files(client) == []
    assert client.get(f"{API}/bookmarks", headers=auth()).json()["total"] == 0
    assert client.get(f"{API}/notes/{note['id']}", headers=auth()).json()["source_document_id"] is None
    events = client.get(f"{API}/student/activities", headers=auth()).json()["items"]
    assert "a.txt" not in str(events) and any(e["activity_type"] == "document_uploaded" and e["title"] is None for e in events)


def test_other_users_cannot_use_a_document(client):  # noqa: F811
    document_id = add(client, b"private", "a.txt").json()["id"]
    path = f"{API}/documents/{document_id}"
    replies = [client.get(path, headers=auth(BOB)), client.get(f"{path}/file", headers=auth(BOB)), client.patch(path, json={"folder": "x"}, headers=auth(BOB)),
               client.post(f"{path}/process", headers=auth(BOB)), client.delete(path, headers=auth(BOB))]
    assert [r.status_code for r in replies] == [404] * 5
    assert client.get(f"{path}/file").status_code == 401
