"""Placement rounds, the resume and watched lectures."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def _time(name: str, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=nullable)


def upgrade() -> None:
    op.create_table(
        "resumes", sa.Column("owner_id", sa.Uuid(), primary_key=True), sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("text", sa.Text(), nullable=False), _time("updated_at"),
    )
    op.create_table(
        "placement_rounds", sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False), sa.Column("title", sa.String(300), nullable=False), sa.Column("track", sa.String(60), nullable=False),
        sa.Column("role", sa.String(120), nullable=False), sa.Column("topic", sa.String(300), nullable=False), sa.Column("status", sa.String(20), nullable=False),
        sa.Column("questions", sa.JSON(), nullable=False), sa.Column("turns", sa.JSON(), nullable=False), sa.Column("time_limit", sa.Integer()),
        sa.Column("report", sa.JSON()), sa.Column("score", sa.Integer()), _time("started_at"), _time("completed_at", nullable=True),
    )
    op.create_index("ix_placement_rounds_owner_id_started_at", "placement_rounds", ["owner_id", "started_at"])
    op.create_table(
        "watched_videos", sa.Column("owner_id", sa.Uuid(), primary_key=True), sa.Column("video_id", sa.String(20), primary_key=True), _time("watched_at"),
    )

    if op.get_bind().dialect.name == "postgresql":
        _protect()


def _protect() -> None:
    """Supabase only: its public API must not reach any table of this app, and deleting an account deletes its data."""
    connection = op.get_bind()
    find = lambda query, **values: connection.scalar(sa.text(query), values)  # noqa: E731
    has_users = find("select to_regclass('auth.users')")
    for name in ("documents", "quizzes", "resumes", "placement_rounds", "watched_videos", "alembic_version"):
        op.execute(f"alter table {name} enable row level security")
        for role in ("anon", "authenticated"):
            if find("select 1 from pg_roles where rolname = :role", role=role):
                op.execute(f"revoke all on table {name} from {role}")
        linked = find("select 1 from pg_constraint where conrelid = to_regclass(:name) and contype = 'f' and confrelid = to_regclass('auth.users')", name=name)
        if has_users and not linked and name != "alembic_version":
            op.execute(f"alter table {name} add constraint fk_{name}_owner foreign key (owner_id) references auth.users(id) on delete cascade")


def downgrade() -> None:
    raise NotImplementedError("Undoing this would delete students' work. Restore a backup instead.")
