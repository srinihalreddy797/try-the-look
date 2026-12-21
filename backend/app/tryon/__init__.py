"""Pick the try-on engine named by the TRYON_PROVIDER setting."""
from app.config import settings
from app.tryon.base import TryOnError, TryOnProvider
from app.tryon.mock import MockProvider

__all__ = ["TryOnError", "TryOnProvider", "get_provider"]


def get_provider() -> TryOnProvider:
    name = settings.tryon_provider.lower()
    if name == "mock":
        return MockProvider(delay_seconds=settings.mock_delay_seconds)
    if name == "hf_space":
        raise TryOnError("The Hugging Face provider is added in Phase 5. Set TRYON_PROVIDER=mock for now.")
    raise TryOnError(f"Unknown TRYON_PROVIDER '{settings.tryon_provider}'. Use 'mock' or 'hf_space'.")
