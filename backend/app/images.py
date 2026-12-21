"""Image helpers shared by uploads and try-on."""
import hashlib
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class InvalidImage(ValueError):
    pass


def load_user_photo(data: bytes, max_side: int) -> Image.Image:
    """Check the bytes really are a jpg/png/webp image, fix phone rotation, shrink if huge.

    Checking the actual file content (not just the file name) stops people uploading
    other kinds of files renamed to .jpg.
    """
    try:
        img = Image.open(BytesIO(data))
        fmt = img.format
        img.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidImage("That file is not an image we can read.") from exc
    if fmt not in ALLOWED_FORMATS:
        raise InvalidImage("Please upload a JPG, PNG or WebP image.")

    img = ImageOps.exif_transpose(img)  # phones store rotation separately; apply it
    img = flatten(img)
    img.thumbnail((max_side, max_side))
    return img


def flatten(img: Image.Image) -> Image.Image:
    """Convert to plain RGB, putting any transparent areas on white."""
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        background = Image.new("RGB", img.size, "white")
        background.paste(img, mask=img.split()[-1])
        return background
    return img.convert("RGB")


def save_jpeg(img: Image.Image, path: Path) -> None:
    """Save as JPEG. Re-encoding also drops EXIF data such as GPS location."""
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "JPEG", quality=90)


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
