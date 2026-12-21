"""Test setup: each test gets a fresh in-memory database, a temporary media folder with
small generated images, and the instant MockProvider."""
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.config import settings
from app.db import get_session
from app.main import app
from app.models import Garment, ModelPhoto


def garment(slug, category, colour, occasion, price):
    return Garment(slug=slug, name=slug.title(), category=category, colour=colour, occasion=occasion,
                   price=price, image_path=f"garments/{slug}.jpg", source="test", license="test")


@pytest.fixture(autouse=True)
def test_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "media_dir", tmp_path)
    monkeypatch.setattr(settings, "mock_delay_seconds", 0)
    monkeypatch.setattr(settings, "tryon_provider", "mock")
    return tmp_path


@pytest.fixture
def session(test_settings):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)
    rows = [
        garment("red-tee", "top", "red", "casual", 799),
        garment("navy-polo", "top", "navy", "casual", 1299),
        garment("pink-jeans", "bottom", "pink", "casual", 1699),
        garment("green-gown", "dress", "green", "party", 4999),
        ModelPhoto(slug="mei", name="Mei", gender="women", image_path="models/mei.jpg", source="test", license="test"),
        ModelPhoto(slug="theo", name="Theo", gender="men", image_path="models/theo.jpg", source="test", license="test"),
    ]
    # Small real image files so try-on has something to work with.
    for row in rows:
        path = test_settings / row.image_path
        path.parent.mkdir(parents=True, exist_ok=True)
        size = (60, 80)
        Image.new("RGB", size, (200, 30, 30) if isinstance(row, Garment) else (120, 120, 120)).save(path)
    with Session(engine) as s:
        s.add_all(rows)
        s.commit()
        yield s


@pytest.fixture
def client(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()
