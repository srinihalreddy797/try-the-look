"""Database tables.

Phase 2: Garment, ModelPhoto. Phase 3: Upload, TryOnJob. Look and User come in later phases.
"""
from datetime import datetime, timezone
from uuid import uuid4

from sqlmodel import Field, SQLModel


def now() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    # Random, unguessable ids: knowing one upload's id doesn't reveal any other.
    return uuid4().hex


class Garment(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    slug: str = Field(unique=True, index=True)
    name: str
    category: str = Field(index=True)  # "top" | "bottom" | "dress"
    colour: str = Field(index=True)
    occasion: str = Field(index=True)  # "casual" | "work" | "party"
    price: int  # in rupees
    image_path: str  # relative to the media folder, e.g. "garments/rose-henley.jpg"
    source: str  # where the image came from (for credits in the report)
    license: str


class ModelPhoto(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    slug: str = Field(unique=True, index=True)
    name: str
    gender: str  # "women" | "men"
    image_path: str
    source: str
    license: str


class Upload(SQLModel, table=True):
    """A photo a user uploaded of themselves. Private: never served from a public folder."""

    id: str = Field(default_factory=new_id, primary_key=True)
    image_path: str  # relative to media folder, e.g. "uploads/<id>.jpg"
    image_hash: str  # sha256 of the stored file, used for the result cache
    created_at: datetime = Field(default_factory=now)


class TryOnJob(SQLModel, table=True):
    """One try-on step: put `garment` on a person.

    The person is an Upload or a ModelPhoto, or (for Mix & Match) the result of an earlier
    job given by base_job_id: e.g. step 1 puts the top on the model, step 2 puts the bottom on
    step 1's result. upload_id / model_id always name the original person, so deleting a user's
    photo also finds and deletes every step built on it.
"""

    id: str = Field(default_factory=new_id, primary_key=True)
    status: str = Field(default="queued", index=True)  # queued | running | done | failed
    upload_id: str | None = Field(default=None, foreign_key="upload.id", index=True)
    model_id: int | None = Field(default=None, foreign_key="modelphoto.id")
    garment_id: int = Field(foreign_key="garment.id")
    base_job_id: str | None = Field(default=None, foreign_key="tryonjob.id")
    provider: str
    cache_key: str = Field(index=True)  # hash of (person image, garment image, provider)
    result_path: str | None = None
    error: str | None = None
    created_at: datetime = Field(default_factory=now)
    finished_at: datetime | None = None


class Look(SQLModel, table=True):
    """A saved look: a finished try-on result someone liked.

    There are no logins yet, so `owner` is a random secret id the browser creates on its first
    visit and sends in the X-Owner-Id header. Only that browser can list or delete its looks.
    The pieces in the look are not stored again: they are read from the job chain (job_id and
    the steps before it), so there is one source of truth.
    """

    id: str = Field(default_factory=new_id, primary_key=True)
    owner: str = Field(index=True)
    job_id: str = Field(foreign_key="tryonjob.id", index=True)
    created_at: datetime = Field(default_factory=now)
