"""Tests for the local GPU provider with a fake AI server: no GPU needed."""
import io

import httpx
import pytest
from PIL import Image

from app.config import settings
from app.tryon import get_provider, provider_label
from app.tryon.base import TryOnError
from app.tryon.local import LocalProvider


@pytest.fixture
def images(tmp_path):
    person, garment = tmp_path / "p.jpg", tmp_path / "g.jpg"
    Image.new("RGB", (60, 80), "grey").save(person)
    Image.new("RGB", (60, 80), "red").save(garment)
    return person, garment


def provider(handler) -> LocalProvider:
    return LocalProvider("http://local-ai", 5, transport=httpx.MockTransport(handler))


def test_sends_photos_and_returns_image(images):
    seen = {}

    def handler(request):
        seen["path"], seen["body"] = request.url.path, request.read()
        out = io.BytesIO()
        Image.new("RGB", (30, 40), "blue").save(out, "JPEG")
        return httpx.Response(200, content=out.getvalue())

    result = provider(handler).run(*images, "dress")
    assert result.size == (30, 40)
    assert seen["path"] == "/try-on"
    assert b"dress" in seen["body"]
    assert images[0].read_bytes() in seen["body"] and images[1].read_bytes() in seen["body"]


@pytest.mark.parametrize("error, message", [
    (httpx.ConnectError("refused"), "isn't running"),
    (httpx.ReadTimeout("slow"), "longer than 5 seconds"),
    (httpx.ReadError("gone"), "stopped while working"),
])
def test_connection_problems_give_clear_messages(images, error, message):
    def handler(request):
        raise error

    with pytest.raises(TryOnError, match=message):
        provider(handler).run(*images, "top")


@pytest.mark.parametrize("status, message", [(507, "out of memory"), (500, "returned an error")])
def test_server_errors_give_clear_messages(images, status, message):
    with pytest.raises(TryOnError, match=message):
        provider(lambda request: httpx.Response(status)).run(*images, "top")


def test_chosen_by_setting(monkeypatch):
    monkeypatch.setattr(settings, "tryon_provider", "local")
    assert isinstance(get_provider(), LocalProvider)
    assert provider_label() == "local:fashn-vton-1.5"  # so results never mix with other engines


def test_local_gpu_gets_a_longer_time_limit(monkeypatch):
    assert settings.active_timeout_seconds == settings.tryon_timeout_seconds
    monkeypatch.setattr(settings, "tryon_provider", "local")
    assert settings.active_timeout_seconds == settings.local_ai_timeout_seconds
