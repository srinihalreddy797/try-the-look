"""Database tables.

Garment and ModelPhoto are added in Phase 2. Look, TryOnJob and User come in later phases.
"""
from sqlmodel import Field, SQLModel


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
