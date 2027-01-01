"""Runs migrations. SQLite is migrated when the API starts. Run Alembic yourself for PostgreSQL."""

from alembic import context

from backend.app.core.config import Settings
from backend.app.core.database import Base, build_engine
from backend.app.models import activity, document, learning, note, placement, quiz  # noqa: F401 (registers the tables)

engine = context.config.attributes.get("engine") or build_engine(Settings().database_url)
with engine.connect() as connection:
    sqlite = connection.dialect.name == "sqlite"
    if sqlite:
        # SQLite changes a table by rebuilding it, which must not delete rows that point to it.
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
    if sqlite:
        connection.commit()
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
