"""Backend settings, read from environment variables, .env, or the Streamlit secrets file."""

import tomllib
from pathlib import Path

from pydantic_settings import BaseSettings, InitSettingsSource, SettingsConfigDict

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
    max_upload_mb: int = 10
    max_pdf_pages: int = 300
    # Development only: lets this computer use the API without signing in.
    dev_preview: bool = False

    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, env_settings, dotenv_settings, file_secret_settings):
        # The first source that has a value wins.
        return init_settings, env_settings, dotenv_settings, InitSettingsSource(settings_cls, _streamlit_secrets())
