"""App settings, read from environment variables / the .env file."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    tryon_provider: str = "mock"
    hf_space_name: str = ""
    hf_token: str = ""
    database_url: str = f"sqlite:///{BACKEND_DIR / 'trythelook.db'}"
    frontend_origin: str = "http://localhost:5173"
    media_dir: Path = BACKEND_DIR / "media"


settings = Settings()
