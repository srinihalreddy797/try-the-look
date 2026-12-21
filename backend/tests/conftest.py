"""Test setup: each test gets a fresh in-memory database with a few sample rows."""
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.db import get_session
from app.main import app
from app.models import Garment, ModelPhoto


def garment(slug, category, colour, occasion, price):
    return Garment(slug=slug, name=slug.title(), category=category, colour=colour, occasion=occasion,
                   price=price, image_path=f"garments/{slug}.jpg", source="test", license="test")


@pytest.fixture
def session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        s.add_all([
            garment("red-tee", "top", "red", "casual", 799),
            garment("navy-polo", "top", "navy", "casual", 1299),
            garment("pink-jeans", "bottom", "pink", "casual", 1699),
            garment("green-gown", "dress", "green", "party", 4999),
            ModelPhoto(slug="mei", name="Mei", gender="women", image_path="models/mei.jpg", source="test", license="test"),
            ModelPhoto(slug="theo", name="Theo", gender="men", image_path="models/theo.jpg", source="test", license="test"),
        ])
        s.commit()
        yield s


@pytest.fixture
def client(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()
