"""A fake try-on for development: pastes the garment photo over the body. No AI, no GPU.

It lets us build and test the whole job flow (upload → job → poll → result) quickly.
The result is stamped "MOCK" so it is never mistaken for real AI output.
"""
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.tryon.base import TryOnProvider

# Where to paste, as fractions of the person photo: (left, top, right, bottom).
BODY_AREA = {
    "top": (0.27, 0.20, 0.73, 0.52),
    "bottom": (0.30, 0.48, 0.70, 0.92),
    "dress": (0.27, 0.20, 0.73, 0.85),
}


class MockProvider(TryOnProvider):
    name = "mock"

    def __init__(self, delay_seconds: float = 0.0):
        self.delay_seconds = delay_seconds

    def run(self, person_image: Path, garment_image: Path, category: str) -> Image.Image:
        time.sleep(self.delay_seconds)  # pretend to be a slow AI model

        person = Image.open(person_image).convert("RGB")
        garment = cut_out_background(Image.open(garment_image).convert("RGB"))

        w, h = person.size
        left, top, right, bottom = BODY_AREA.get(category, BODY_AREA["top"])
        box_w, box_h = int((right - left) * w), int((bottom - top) * h)
        garment.thumbnail((box_w, box_h))
        x = int(left * w + (box_w - garment.width) / 2)
        y = int(top * h)
        person.paste(garment, (x, y), garment)

        stamp(person, "MOCK TRY-ON")
        return person


def cut_out_background(img: Image.Image, threshold: int = 235) -> Image.Image:
    """Make near-white pixels transparent (product photos sit on white backgrounds)."""
    rgba = img.convert("RGBA")
    rgba.putdata([
        (r, g, b, 0) if r > threshold and g > threshold and b > threshold else (r, g, b, 255)
        for r, g, b, _ in rgba.getdata()
    ])
    return rgba


def stamp(img: Image.Image, text: str) -> None:
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=max(14, img.width // 28))  # label grows with the photo
    pad = max(8, img.width // 60)
    box = draw.textbbox((0, 0), text, font=font)
    draw.rectangle((pad, pad, pad * 3 + box[2], pad * 3 + box[3]), fill="black")
    draw.text((pad * 2, pad * 2), text, fill="white", font=font)
