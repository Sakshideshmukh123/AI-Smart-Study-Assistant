"""Migrations build the same tables as the models and keep existing data."""

import json
import sqlite3
from uuid import uuid4

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from backend.app.core.database import Base, build_engine, migrate
from backend.app.repositories import quizzes
from sqlalchemy.orm import Session


@pytest.fixture
def engine(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'm.db'}")
    yield engine
    engine.dispose()


def test_migrations_match_the_models(engine):
    migrate(engine)
    with engine.connect() as connection:
        differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    assert differences == []


def test_an_old_database_keeps_its_documents_and_results(engine, tmp_path):
    owner, quiz, unfinished = uuid4(), uuid4(), uuid4()
    question = {"topic": "t", "topic_title": "T", "question": "?", "options": list("abcd"), "answer": 1, "explanation": "e", "document": "d", "page": 1}
    with sqlite3.connect(tmp_path / "m.db") as old:
        old.executescript("""
            create table documents (id char(32) primary key not null, owner_id char(32) not null, category varchar(20) not null,
                filename varchar(255) not null, pages integer not null, text text not null, created_at datetime not null);
            create index ix_documents_owner_id on documents (owner_id);
            create table quizzes (id char(32) primary key not null, owner_id char(32) not null, mode varchar(20) not null, questions json not null,
                answers json, created_at datetime not null, submitted_at datetime);
            create index ix_quizzes_owner_id on quizzes (owner_id);
        """)
        now = "2026-12-01 10:00:00.000000"
        old.execute("insert into documents values (?, ?, 'notes', 'a.pdf', 2, 'text', ?)", (uuid4().hex, owner.hex, now))
        for item, answers, submitted in ((quiz, "[1, null]", now), (unfinished, None, None)):
            old.execute("insert into quizzes values (?, ?, 'notes', ?, ?, ?, ?)", (item.hex, owner.hex, json.dumps([question] * 2), answers, now, submitted))
    old.close()
    migrate(engine)
    migrate(engine)  # Running again changes nothing.
    with Session(engine) as session:
        [attempt] = quizzes.submitted_attempts(session, owner)
        assert (attempt.quiz_id, attempt.score, attempt.total_marks, attempt.duration_seconds) == (quiz, 1, 2, None)
        assert [r.submitted_answer for r in attempt.responses] == [1, None]
        from backend.app.repositories import documents
        [document] = documents.list_for_owner(session, owner)
        assert document.status == "ready" and document.tags == [] and not document.has_original
