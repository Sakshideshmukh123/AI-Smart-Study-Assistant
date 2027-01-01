"""The documents and quizzes tables as they were before migrations. Existing tables are kept."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    existing = sa.inspect(op.get_bind()).get_table_names()
    if "documents" not in existing:
        op.create_table(
            "documents",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("owner_id", sa.Uuid(), nullable=False),
            sa.Column("category", sa.String(20), nullable=False),
            sa.Column("filename", sa.String(255), nullable=False),
            sa.Column("pages", sa.Integer(), nullable=False),
            sa.Column("text", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_documents_owner_id", "documents", ["owner_id"])
    if "quizzes" not in existing:
        op.create_table(
            "quizzes",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("owner_id", sa.Uuid(), nullable=False),
            sa.Column("mode", sa.String(20), nullable=False),
            sa.Column("questions", sa.JSON(), nullable=False),
            sa.Column("answers", sa.JSON(none_as_null=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("submitted_at", sa.DateTime(timezone=True)),
        )
        op.create_index("ix_quizzes_owner_id", "quizzes", ["owner_id"])


def downgrade() -> None:
    raise NotImplementedError("The first migration cannot be undone, because it may have found existing data.")
