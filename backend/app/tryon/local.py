"""Real AI try-on on this computer's own GPU: no daily limit, no internet, photos never leave.

The AI model runs in a separate program (local_ai/server.py); this class just sends it the two
photos and gets the finished picture back.
"""
import io
from pathlib import Path

import httpx
from PIL import Image

from app.tryon.base import TryOnError, TryOnProvider


class LocalProvider(TryOnProvider):
    name = "local:fashn-vton-1.5"

    def __init__(self, url: str, timeout_seconds: float, transport: httpx.BaseTransport | None = None):
        self.url, self.timeout_seconds, self.transport = url, timeout_seconds, transport

    def run(self, person_image: Path, garment_image: Path, category: str) -> Image.Image:
        # Connecting should be instant; only waiting for the picture may be slow.
        timeout = httpx.Timeout(self.timeout_seconds, connect=5)
        try:
            # trust_env=False: never send the photo through a proxy.
            with httpx.Client(timeout=timeout, transport=self.transport, trust_env=False) as client:
                response = client.post(
                    f"{self.url.rstrip('/')}/try-on",
                    files={"person": person_image.read_bytes(), "garment": garment_image.read_bytes()},
                    data={"category": category},
                )
        except httpx.ConnectError as exc:
            raise TryOnError("The AI on this computer isn't running. Start local_ai/server.py and wait until it says Ready.") from exc
        except httpx.TimeoutException as exc:
            raise TryOnError(f"The AI took longer than {int(self.timeout_seconds)} seconds. Please try again.") from exc
        except httpx.TransportError as exc:
            raise TryOnError("The AI on this computer stopped while working. Restart local_ai/server.py and try again.") from exc

        if response.status_code == 507:
            raise TryOnError("The graphics card ran out of memory. Close games or other heavy programs and try again.")
        if response.status_code != 200:
            raise TryOnError("The AI on this computer returned an error. Please try again, or try a different photo.")
        return Image.open(io.BytesIO(response.content)).convert("RGB")
