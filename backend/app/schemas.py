"""Shapes of the JSON the API sends back (kept separate from the DB tables)."""
from pydantic import BaseModel


class GarmentOut(BaseModel):
    id: int
    slug: str
    name: str
    category: str
    colour: str
    occasion: str
    price: int
    image_url: str


class ModelPhotoOut(BaseModel):
    id: int
    slug: str
    name: str
    gender: str
    image_url: str


class FilterOptions(BaseModel):
    categories: list[str]
    colours: list[str]
    occasions: list[str]
    min_price: int
    max_price: int


def media_url(path: str) -> str:
    return f"/media/{path}"
