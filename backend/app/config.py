"""App settings, read from environment variables / the .env file."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    tryon_provider: str = "mock"
    hf_space_name: str = ""
    hf_token: str = ""
    local_ai_url: str = "http://127.0.0.1:8001"  # local_ai/server.py
    database_url: str = f"sqlite:///{BACKEND_DIR / 'trythelook.db'}"
    frontend_origin: str = "http://localhost:5173"
    media_dir: Path = BACKEND_DIR / "media"

    # Uploads
    max_upload_mb: int = 10
    max_image_side: int = 1536  # larger photos are shrunk to this before try-on

    # Give up on an AI try-on after this many seconds
    tryon_timeout_seconds: float = 180
    # A laptop GPU is slower (about 2 minutes each) and does one at a time, so allow for waiting in line
    local_ai_timeout_seconds: float = 600

    # MockProvider waits this long to imitate a slow AI model (set 0 in tests)
    mock_delay_seconds: float = 2.0

    @property
    def active_timeout_seconds(self) -> float:
        """The time limit for the engine in use."""
        return self.local_ai_timeout_seconds if self.tryon_provider.lower() == "local" else self.tryon_timeout_seconds


settings = Settings()
