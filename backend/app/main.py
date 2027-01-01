"""ExamPrep AI API. Run from the project folder:

    python -m uvicorn backend.app.main:create_app --factory --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api import coach, documents, health, learning, placement, quizzes, study, workspace
from backend.app.core.config import Settings
from backend.app.core.database import build_engine, migrate
from backend.app.core.errors import register_error_handlers
from backend.app.core.limits import BodySizeLimit
from backend.app.core.rate_limit import RateLimiter
from backend.app.core.website import SecurityHeaders, serve_website
from backend.app.services.storage import FileStore


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = build_engine(settings.database_url)
    if settings.dev_preview and engine.dialect.name != "sqlite":
        raise RuntimeError("DEV_PREVIEW skips sign-in, so it only works with a local SQLite database.")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # A shared PostgreSQL database is changed on purpose, with "python -m alembic upgrade head".
        if engine.dialect.name == "sqlite":
            migrate(engine)
        yield
        engine.dispose()

    app = FastAPI(title="ExamPrep AI API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.store = FileStore(settings.upload_path)
    app.state.ai_limiter = RateLimiter(settings.ai_request_limit)
    register_error_handlers(app)
    # Allow a little more than the file limit for the rest of the form.
    app.add_middleware(BodySizeLimit, max_bytes=settings.max_upload_mb * 1024 * 1024 + 64 * 1024)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Total-Count"],
    )
    for area in (health, documents, study, quizzes, coach, learning, workspace, placement):
        app.include_router(area.router, prefix="/api/v1")
    app.add_middleware(SecurityHeaders)
    if settings.website_dir:
        serve_website(app, settings.website_dir)
    return app
