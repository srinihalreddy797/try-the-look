"""Pick the try-on engine named by the TRYON_PROVIDER setting."""
from app.config import settings
from app.tryon.base import TryOnError, TryOnProvider
from app.tryon.local import LocalProvider
from app.tryon.mock import MockProvider

__all__ = ["TryOnError", "TryOnProvider", "get_provider", "provider_label"]


def provider_label() -> str:
    """A name for the engine in use, stored with each job and part of the cache key, so results
    from different AI models are never mixed up (important when comparing models for the report)."""
    if settings.tryon_provider.lower() == "hf_space":
        return f"hf_space:{settings.hf_space_name}"
    if settings.tryon_provider.lower() == "local":
        return LocalProvider.name
    return settings.tryon_provider.lower()


def get_provider() -> TryOnProvider:
    name = settings.tryon_provider.lower()
    if name == "mock":
        return MockProvider(delay_seconds=settings.mock_delay_seconds)
    if name == "hf_space":
        from app.tryon.hf_space import HFSpaceProvider

        return HFSpaceProvider(settings.hf_space_name, settings.hf_token, settings.tryon_timeout_seconds)
    if name == "local":
        return LocalProvider(settings.local_ai_url, settings.local_ai_timeout_seconds)
    raise TryOnError(f"Unknown TRYON_PROVIDER '{settings.tryon_provider}'. Use 'mock', 'hf_space' or 'local'.")
