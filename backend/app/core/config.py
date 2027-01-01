"""Backend settings, read from environment variables, .env, or the Streamlit secrets file."""

import tomllib
from pathlib import Path

from pydantic_settings import BaseSettings, InitSettingsSource, SettingsConfigDict
from sqlalchemy.engine import make_url

PROJECT_ROOT = Path(__file__).resolve().parents[3]
STREAMLIT_SECRETS = PROJECT_ROOT / ".streamlit" / "secrets.toml"


def _streamlit_secrets() -> dict:
    """Settings already entered for the Streamlit app, so they are not typed twice."""
    if not STREAMLIT_SECRETS.exists():
        return {}
    values = tomllib.loads(STREAMLIT_SECRETS.read_text(encoding="utf-8"))
    return {name.lower(): values[name] for name in ("SUPABASE_URL", "SUPABASE_KEY", "GEMINI_API_KEY") if values.get(name)}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    supabase_url: str = ""
    supabase_key: str = ""
    gemini_api_key: str = ""
    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'data' / 'examprep.db').as_posix()}"
    cors_origins: list[str] = ["http://localhost:5173"]
    # Original files. Empty puts them next to the SQLite database, or in data/uploads.
    upload_dir: Path | None = None
    # The built website (frontend/dist), when the API also serves it. Empty in development, where Vite serves it.
    website_dir: Path | None = None
    # AI requests each user can make in 10 minutes.
    ai_request_limit: int = 20
    max_upload_mb: int = 10
    max_pdf_pages: int = 300
    # Development only: lets this computer use the API without signing in.
    dev_preview: bool = False

    @property
    def upload_path(self) -> Path:
        if self.upload_dir:
            return self.upload_dir.resolve()
        url = make_url(self.database_url)
        folder = Path(url.database).parent if url.get_backend_name() == "sqlite" and url.database else PROJECT_ROOT / "data"
        return (folder / "uploads").resolve()

    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, env_settings, dotenv_settings, file_secret_settings):
        # The first source that has a value wins.
        return init_settings, env_settings, dotenv_settings, InitSettingsSource(settings_cls, _streamlit_secrets())
