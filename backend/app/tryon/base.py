"""The interface every try-on engine must follow.

Swapping AI models only means writing a new class with a `run` method; the rest of the
app (jobs, caching, pages) does not change.
"""
from abc import ABC, abstractmethod
from pathlib import Path

from PIL import Image


class TryOnError(RuntimeError):
    """The provider could not produce a result. The message is shown to the user."""


class TryOnProvider(ABC):
    name: str = "base"

    @abstractmethod
    def run(self, person_image: Path, garment_image: Path, category: str) -> Image.Image:
        """Return a new image of the person wearing the garment.

        category is "top", "bottom" or "dress", so the model knows which body area to change.
        This may be slow (seconds to minutes); it is always called from a background job.
        """
