"""Real AI try-on, using a free Hugging Face Space through `gradio_client`.

Each Space has its own inputs, so a small "adapter" function per Space translates our
(person photo, garment photo, category) into that Space's call. Add a Space = add an adapter.

Supported:
  fashn-ai/fashn-vton-1.5  tops, bottoms and dresses (default; needed for Mix & Match)
  yisol/IDM-VTON           tops only
"""
import concurrent.futures
import shutil
import tempfile
from functools import lru_cache
from pathlib import Path

import httpx
from PIL import Image

from app.tryon.base import TryOnError, TryOnProvider


NETWORK_ERROR = ("Couldn't reach the AI service: the internet connection is offline or too slow. "
                 "Check the connection and try again.")


def fashn_call(client, person: Path, garment: Path, category: str):
    from gradio_client import handle_file

    return client.submit(
        handle_file(str(person)),
        handle_file(str(garment)),
        {"top": "tops", "bottom": "bottoms", "dress": "one-pieces"}[category],
        "flat-lay",  # our garment photos are product shots, not worn by a model
        30,  # sampling steps: fewer = faster and uses less free GPU time (default 50)
        1.5,  # guidance scale (Space default)
        42,  # fixed seed so the same inputs give the same picture
        True,  # segmentation_free (Space default)
        api_name="/try_on",
    )


def idm_vton_call(client, person: Path, garment: Path, category: str):
    from gradio_client import handle_file

    if category != "top":
        raise TryOnError("IDM-VTON can only try on tops. Switch HF_SPACE_NAME to fashn-ai/fashn-vton-1.5 for bottoms and dresses.")
    return client.submit(
        {"background": handle_file(str(person)), "layers": [], "composite": None},
        handle_file(str(garment)),
        "a top",  # garment description (required by this Space)
        True,  # auto-mask the body
        False,  # don't crop
        30,  # denoising steps
        42,  # seed
        api_name="/tryon",
    )


ADAPTERS = {
    "fashn-ai/fashn-vton-1.5": fashn_call,
    "yisol/IDM-VTON": idm_vton_call,
}


@lru_cache(maxsize=4)
def connect(space: str, token: str | None):
    """Connecting downloads the Space's API description; do it once and reuse."""
    from gradio_client import Client

    return Client(space, hf_token=token or None, verbose=False)


class HFSpaceProvider(TryOnProvider):
    def __init__(self, space: str, token: str = "", timeout_seconds: float = 180):
        if not space:
            raise TryOnError("HF_SPACE_NAME is not set in .env. Try fashn-ai/fashn-vton-1.5.")
        if space not in ADAPTERS:
            raise TryOnError(f"No adapter for Space '{space}'. Supported: {', '.join(ADAPTERS)}.")
        self.space, self.token, self.timeout_seconds = space, token, timeout_seconds
        self.name = f"hf_space:{space}"

    def run(self, person_image: Path, garment_image: Path, category: str) -> Image.Image:
        try:
            client = connect(self.space, self.token)
        except httpx.TransportError as exc:  # no internet, or too slow
            raise TryOnError(NETWORK_ERROR) from exc
        except Exception as exc:  # Space asleep, broken or unreachable
            raise TryOnError(f"Couldn't reach the AI service ({self.space}). It may be down or starting up; try again in a minute.") from exc

        job = ADAPTERS[self.space](client, person_image, garment_image, category)
        try:
            output = job.result(timeout=self.timeout_seconds)
        except concurrent.futures.TimeoutError as exc:
            job.cancel()
            raise TryOnError(f"The AI took longer than {int(self.timeout_seconds)} seconds. The free GPU may be busy; please try again.") from exc
        except Exception as exc:
            raise TryOnError(friendly_error(exc, has_token=bool(self.token))) from exc

        return load_output(output)


def friendly_error(exc: Exception, has_token: bool = False) -> str:
    if isinstance(exc, httpx.TransportError):  # connection failed or timed out while sending/receiving
        return NETWORK_ERROR
    text = str(exc).lower()
    if "quota" in text or "runs limit" in text or ("gpu" in text and "exceed" in text):
        if has_token:
            return ("Today's free AI GPU limit for this Hugging Face account is used up. "
                    "It resets within 24 hours (Hugging Face PRO gives more).")
        return "The free AI GPU quota is used up for now. Add HF_TOKEN in .env for more, or try again later."
    if "queue" in text and "full" in text:
        return "The AI service is busy right now. Please try again in a minute."
    return "The AI service returned an error. Please try again, or try a different photo."


def load_output(output) -> Image.Image:
    """Spaces return a file path, a dict with a path, or a tuple whose first item is the image."""
    if isinstance(output, (list, tuple)):
        output = output[0]
    if isinstance(output, dict):
        output = output.get("path") or output.get("url")
    if not output:
        raise TryOnError("The AI service returned no image.")
    # gradio_client saves results in a temp folder; copy into memory and let the file go.
    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp) / "result"
        shutil.copyfile(output, local)
        with Image.open(local) as img:
            return img.convert("RGB")
