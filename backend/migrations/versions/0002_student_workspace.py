"""Student workspace: subjects, notes, goals, tasks, sessions, attempts, recommendations, bookmarks and activity.

Answers that were saved inside a quiz become a submitted attempt, so no result is lost.
"""

from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

NEW_TABLES = [
    "student_preferences", "subjects", "topics", "learning_goals", "study_tasks", "study_sessions", "notes",
    "assessment_attempts", "question_responses", "recommendations", "bookmarks", "activity_logs",
]


def _time(name: str, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def _text(name: str, size: int | None = None, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.String(size) if size else sa.Text(), nullable=nullable)


def _link(name: str, target: str, ondelete: str, nullable: bool = True) -> sa.Column:
    return sa.Column(name, sa.Uuid(), sa.ForeignKey(f"{target}.id", ondelete=ondelete), nullable=nullable)


def _table(name: str, *columns, owner: bool = True) -> None:
    first = [sa.Column("id", sa.Uuid(), primary_key=True)]
    if owner:
        first.append(sa.Column("owner_id", sa.Uuid(), nullable=False))
    op.create_table(name, *first, *columns)


def _open_index(name: str, table: str, columns: list[str], where: str) -> None:
    op.create_index(name, table, columns, unique=True, sqlite_where=sa.text(where), postgresql_where=sa.text(where))


def upgrade() -> None:
    integer, boolean, json = sa.Integer(), sa.Boolean(), sa.JSON()

    op.create_table("student_preferences", sa.Column("owner_id", sa.Uuid(), primary_key=True), _text("timezone", 64))
    _table("subjects", _text("name", 120), _text("description"), _text("priority", 10), sa.Column("target_date", sa.Date()),
           _text("status", 10), _time("created_at"))
    _table("topics", _link("subject_id", "subjects", "CASCADE", nullable=False), _text("title", 300), _text("description"),
           sa.Column("position", integer, nullable=False), _text("evidence_key", 200, nullable=True), _time("completed_at", True), _time("created_at"))
    _table("learning_goals", _link("subject_id", "subjects", "SET NULL"), _text("title", 200), _text("description"), _text("goal_type", 30),
           _text("metric", 30), sa.Column("target_value", integer, nullable=False), sa.Column("current_value", integer, nullable=False),
           _text("priority", 10), sa.Column("start_date", sa.Date(), nullable=False), sa.Column("deadline", sa.Date()),
           _time("completed_at", True), _time("created_at"))
    _table("study_tasks", _link("subject_id", "subjects", "SET NULL"), _text("title", 200), _text("description"), _time("scheduled_at"),
           _time("deadline", True), sa.Column("estimated_minutes", integer, nullable=False), _text("priority", 10), _text("source", 20),
           _time("completed_at", True), _time("created_at"))
    _table("study_sessions", _link("subject_id", "subjects", "SET NULL"), sa.Column("planned_minutes", integer, nullable=False), _text("status", 20),
           sa.Column("active_seconds", integer, nullable=False), _time("resumed_at", True), _time("started_at"), _time("ended_at", True))

    with op.batch_alter_table("documents") as table:
        table.add_column(sa.Column("subject_id", sa.Uuid()))
        table.add_column(_text("storage_key", 120, nullable=True))
        table.add_column(sa.Column("file_type", sa.String(10), nullable=False, server_default="pdf"))
        table.add_column(sa.Column("file_size", integer))
        table.add_column(sa.Column("status", sa.String(20), nullable=False, server_default="ready"))
        table.add_column(_text("processing_error", 300, nullable=True))
        table.add_column(sa.Column("folder", sa.String(80), nullable=False, server_default=""))
        table.add_column(sa.Column("tags", json, nullable=False, server_default="[]"))
        table.add_column(sa.Column("is_favorite", boolean, nullable=False, server_default=sa.false()))
        table.add_column(sa.Column("updated_at", sa.DateTime(timezone=True)))
        table.add_column(sa.Column("last_opened_at", sa.DateTime(timezone=True)))
        table.create_foreign_key("fk_documents_subject_id", "subjects", ["subject_id"], ["id"], ondelete="SET NULL")
    op.execute("update documents set updated_at = created_at")
    with op.batch_alter_table("documents") as table:
        table.alter_column("updated_at", existing_type=sa.DateTime(timezone=True), nullable=False)

    with op.batch_alter_table("quizzes") as table:
        table.add_column(sa.Column("subject_id", sa.Uuid()))
        table.add_column(sa.Column("title", sa.String(200), nullable=False, server_default="Practice quiz"))
        table.create_foreign_key("fk_quizzes_subject_id", "subjects", ["subject_id"], ["id"], ondelete="SET NULL")

    _table("notes", _link("subject_id", "subjects", "SET NULL"), _link("source_document_id", "documents", "SET NULL"), _text("title", 200),
           _text("content"), _text("origin", 10), sa.Column("tags", json, nullable=False), sa.Column("sources", json, nullable=False),
           sa.Column("is_pinned", boolean, nullable=False), sa.Column("is_favorite", boolean, nullable=False), _time("created_at"), _time("updated_at"))
    _table("assessment_attempts", _link("quiz_id", "quizzes", "CASCADE", nullable=False), _text("status", 20),
           sa.Column("is_retry", boolean, nullable=False), sa.Column("score", integer), sa.Column("total_marks", integer, nullable=False),
           sa.Column("duration_seconds", integer), _time("started_at"), _time("submitted_at", True))
    _table("question_responses", _link("attempt_id", "assessment_attempts", "CASCADE", nullable=False), sa.Column("position", integer, nullable=False),
           _text("topic", 200), _text("topic_title", 300), sa.Column("submitted_answer", integer), sa.Column("is_correct", boolean, nullable=False),
           sa.Column("awarded_marks", integer, nullable=False),
           sa.UniqueConstraint("attempt_id", "position", name="uq_question_responses_attempt_id_position"), owner=False)
    _table("recommendations", _link("subject_id", "subjects", "SET NULL"), _text("source", 20), _text("recommendation_type", 30), _text("rule_key", 260),
           _text("title", 300), _text("reason"), _text("evidence"), _text("action_label", 80), _text("action_url", 400), _text("priority", 10),
           _text("status", 20), _time("created_at"), _time("updated_at"))
    _table("bookmarks", _link("subject_id", "subjects", "SET NULL"), _text("resource_type", 20), sa.Column("resource_id", sa.Uuid()),
           sa.Column("position", integer), _text("title", 300), _text("content"), _text("annotation"), _time("created_at"))
    _table("activity_logs", _text("activity_type", 40), _text("resource_type", 20), sa.Column("resource_id", sa.Uuid(), nullable=False), _time("created_at"))

    for name, columns in [
        ("subjects", ["owner_id"]), ("topics", ["owner_id"]), ("topics", ["subject_id"]), ("learning_goals", ["owner_id"]),
        ("learning_goals", ["subject_id"]), ("study_tasks", ["owner_id", "scheduled_at"]), ("study_tasks", ["subject_id"]),
        ("study_sessions", ["owner_id", "started_at"]), ("study_sessions", ["subject_id"]), ("documents", ["subject_id"]),
        ("quizzes", ["subject_id"]), ("notes", ["owner_id"]), ("notes", ["subject_id"]), ("notes", ["source_document_id"]),
        ("assessment_attempts", ["quiz_id"]), ("assessment_attempts", ["owner_id", "submitted_at"]), ("recommendations", ["owner_id"]),
        ("recommendations", ["subject_id"]), ("bookmarks", ["owner_id"]), ("bookmarks", ["subject_id"]), ("bookmarks", ["resource_id"]),
        ("activity_logs", ["owner_id", "created_at"]),
    ]:
        op.create_index(f"ix_{name}_{'_'.join(columns)}", name, columns)
    _open_index("uq_study_sessions_open", "study_sessions", ["owner_id"], "status in ('running', 'paused')")
    _open_index("uq_assessment_attempts_open", "assessment_attempts", ["quiz_id"], "status = 'in_progress'")
    _open_index("uq_recommendations_open", "recommendations", ["owner_id", "rule_key"], "status in ('active', 'accepted')")

    _move_answers()
    with op.batch_alter_table("quizzes") as table:
        table.drop_column("answers")
        table.drop_column("submitted_at")
    if op.get_bind().dialect.name == "postgresql":
        _protect()


def _move_answers() -> None:
    moment = sa.DateTime(timezone=True)
    quizzes = sa.table("quizzes", *(sa.column(n, t) for n, t in [
        ("id", sa.Uuid()), ("owner_id", sa.Uuid()), ("questions", sa.JSON()), ("answers", sa.JSON()), ("created_at", moment), ("submitted_at", moment)]))
    attempts = sa.table("assessment_attempts", *(sa.column(n, t) for n, t in [
        ("id", sa.Uuid()), ("owner_id", sa.Uuid()), ("quiz_id", sa.Uuid()), ("status", sa.String()), ("is_retry", sa.Boolean()), ("score", sa.Integer()),
        ("total_marks", sa.Integer()), ("started_at", moment), ("submitted_at", moment)]))
    responses = sa.table("question_responses", *(sa.column(n, t) for n, t in [
        ("id", sa.Uuid()), ("attempt_id", sa.Uuid()), ("position", sa.Integer()), ("topic", sa.String()), ("topic_title", sa.String()),
        ("submitted_answer", sa.Integer()), ("is_correct", sa.Boolean()), ("awarded_marks", sa.Integer())]))
    connection = op.get_bind()
    for quiz in connection.execute(sa.select(quizzes).where(quizzes.c.submitted_at.is_not(None))).all():
        attempt_id, marked = uuid4(), list(zip(quiz.questions, quiz.answers))
        # The time taken was not recorded, so duration_seconds stays empty.
        connection.execute(attempts.insert().values(
            id=attempt_id, owner_id=quiz.owner_id, quiz_id=quiz.id, status="submitted", is_retry=False, total_marks=len(marked),
            score=sum(a == q["answer"] for q, a in marked), started_at=quiz.created_at, submitted_at=quiz.submitted_at))
        for position, (question, answer) in enumerate(marked):
            correct = answer == question["answer"]
            connection.execute(responses.insert().values(
                id=uuid4(), attempt_id=attempt_id, position=position, topic=question["topic"][:200], topic_title=question["topic_title"][:300],
                submitted_answer=answer, is_correct=correct, awarded_marks=int(correct)))


def _protect() -> None:
    """Supabase only: browsers must not read these tables directly, and deleting an account deletes its data."""
    connection = op.get_bind()
    has_role = lambda name: connection.scalar(sa.text("select 1 from pg_roles where rolname = :name"), {"name": name})  # noqa: E731
    has_users = connection.scalar(sa.text("select to_regclass('auth.users')"))
    for name in NEW_TABLES:
        op.execute(f"alter table {name} enable row level security")
        for role in ("anon", "authenticated"):
            if has_role(role):
                op.execute(f"revoke all on table {name} from {role}")
        if has_users and name != "question_responses":
            op.execute(f"alter table {name} add constraint fk_{name}_owner foreign key (owner_id) references auth.users(id) on delete cascade")


def downgrade() -> None:
    raise NotImplementedError("Undoing this would delete students' work. Restore a backup instead.")
