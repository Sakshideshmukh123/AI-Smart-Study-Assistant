"""ExamPrep AI API. Run from the project folder:

    python -m uvicorn backend.app.main:create_app --factory --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api import coach, documents, health, quizzes, study
from backend.app.core.config import Settings
from backend.app.core.database import Base, build_engine
from backend.app.core.errors import register_error_handlers
from backend.app.core.limits import BodySizeLimit


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = build_engine(settings.database_url)
    if settings.dev_preview and engine.dialect.name != "sqlite":
        raise RuntimeError("DEV_PREVIEW skips sign-in, so it only works with a local SQLite database.")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # PostgreSQL tables come from supabase/*.sql, which also sets access rules.
        if engine.dialect.name == "sqlite":
            Base.metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(title="ExamPrep AI API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    register_error_handlers(app)
    # Allow a little more than the file limit for the rest of the form.
    app.add_middleware(BodySizeLimit, max_bytes=settings.max_upload_mb * 1024 * 1024 + 64 * 1024)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.include_router(health.router, prefix="/api/v1")
    app.include_router(documents.router, prefix="/api/v1")
    app.include_router(study.router, prefix="/api/v1")
    app.include_router(quizzes.router, prefix="/api/v1")
    app.include_router(coach.router, prefix="/api/v1")
    return app
