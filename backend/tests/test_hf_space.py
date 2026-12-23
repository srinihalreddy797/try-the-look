"""Tests for the Hugging Face provider with a fake Space: no internet or GPU needed."""
import concurrent.futures

import httpx
import pytest
from PIL import Image

from app.config import settings
from app.tryon import hf_space, provider_label
from app.tryon.base import TryOnError
from app.tryon.hf_space import HFSpaceProvider


class FakeJob:
    def __init__(self, outcome):
        self.outcome = outcome
        self.cancelled = False

    def result(self, timeout=None):
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        return self.outcome

    def cancel(self):
        self.cancelled = True


class FakeClient:
    """Records what the provider sends and returns a prepared result."""

    def __init__(self, outcome):
        self.outcome, self.calls = outcome, []

    def submit(self, *args, api_name):
        self.calls.append((args, api_name))
        self.job = FakeJob(self.outcome)
        return self.job


@pytest.fixture
def images(tmp_path):
    person, garment, out = tmp_path / "p.jpg", tmp_path / "g.jpg", tmp_path / "out.webp"
    Image.new("RGB", (60, 80), "grey").save(person)
    Image.new("RGB", (60, 80), "red").save(garment)
    Image.new("RGB", (60, 80), "blue").save(out, "WEBP")
    return person, garment, out


def use_fake(monkeypatch, outcome) -> FakeClient:
    fake = FakeClient(outcome)
    monkeypatch.setattr(hf_space, "connect", lambda space, token: fake)
    return fake


def test_fashn_maps_category_and_returns_image(monkeypatch, images):
    person, garment, out = images
    fake = use_fake(monkeypatch, {"path": str(out)})
    result = HFSpaceProvider("fashn-ai/fashn-vton-1.5").run(person, garment, "bottom")
    assert result.size == (60, 80)
    args, api_name = fake.calls[0]
    assert api_name == "/try_on"
    assert args[2] == "bottoms" and args[3] == "flat-lay"


def test_idm_vton_rejects_bottoms(monkeypatch, images):
    person, garment, _ = images
    use_fake(monkeypatch, None)
    with pytest.raises(TryOnError, match="only try on tops"):
        HFSpaceProvider("yisol/IDM-VTON").run(person, garment, "bottom")


def test_idm_vton_tuple_output(monkeypatch, images):
    person, garment, out = images
    use_fake(monkeypatch, (str(out), "mask.png"))
    assert HFSpaceProvider("yisol/IDM-VTON").run(person, garment, "top").size == (60, 80)


def test_timeout_gives_friendly_error_and_cancels(monkeypatch, images):
    person, garment, _ = images
    fake = use_fake(monkeypatch, concurrent.futures.TimeoutError())
    with pytest.raises(TryOnError, match="longer than 5 seconds"):
        HFSpaceProvider("fashn-ai/fashn-vton-1.5", timeout_seconds=5).run(person, garment, "top")
    assert fake.job.cancelled


def test_quota_error_is_explained(monkeypatch, images):
    person, garment, _ = images
    use_fake(monkeypatch, RuntimeError("You have exceeded your free GPU quota (60s left)"))
    with pytest.raises(TryOnError, match="quota"):
        HFSpaceProvider("fashn-ai/fashn-vton-1.5").run(person, garment, "top")


def test_unreachable_space(monkeypatch, images):
    person, garment, _ = images

    def broken(space, token):
        raise ValueError("Space is in RUNTIME_ERROR")

    monkeypatch.setattr(hf_space, "connect", broken)
    with pytest.raises(TryOnError, match="Couldn't reach"):
        HFSpaceProvider("fashn-ai/fashn-vton-1.5").run(person, garment, "top")


def test_unknown_space_and_missing_name():
    with pytest.raises(TryOnError, match="No adapter"):
        HFSpaceProvider("someone/other-space")
    with pytest.raises(TryOnError, match="HF_SPACE_NAME"):
        HFSpaceProvider("")


def test_provider_label_includes_space(monkeypatch):
    monkeypatch.setattr(settings, "tryon_provider", "hf_space")
    monkeypatch.setattr(settings, "hf_space_name", "yisol/IDM-VTON")
    assert provider_label() == "hf_space:yisol/IDM-VTON"


def test_daily_limit_with_token_says_it_resets(monkeypatch, images):
    person, garment, _ = images
    use_fake(monkeypatch, RuntimeError("You have exceeded your ZeroGPU runs limit. Subscribe to Hugging Face PRO"))
    with pytest.raises(TryOnError, match="resets within 24 hours"):
        HFSpaceProvider("fashn-ai/fashn-vton-1.5", token="hf_test").run(person, garment, "top")


def test_slow_internet_during_try_on_is_explained(monkeypatch, images):
    person, garment, _ = images
    use_fake(monkeypatch, httpx.WriteTimeout("The write operation timed out"))
    with pytest.raises(TryOnError, match="offline or too slow"):
        HFSpaceProvider("fashn-ai/fashn-vton-1.5").run(person, garment, "top")


def test_no_internet_when_connecting_is_explained(monkeypatch, images):
    person, garment, _ = images

    def offline(space, token):
        raise httpx.ConnectTimeout("timed out")

    monkeypatch.setattr(hf_space, "connect", offline)
    with pytest.raises(TryOnError, match="offline or too slow"):
        HFSpaceProvider("fashn-ai/fashn-vton-1.5").run(person, garment, "top")
