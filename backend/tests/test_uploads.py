from io import BytesIO

from PIL import Image

from app.config import settings


def image_bytes(fmt="JPEG", size=(300, 400)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", size, "blue").save(buf, fmt)
    return buf.getvalue()


def upload(client, data, name="me.jpg", content_type="image/jpeg"):
    return client.post("/api/uploads", files={"file": (name, data, content_type)})


def test_upload_and_view_photo(client):
    res = upload(client, image_bytes())
    assert res.status_code == 201
    body = res.json()
    image = client.get(body["image_url"])
    assert image.status_code == 200
    assert "no-store" in image.headers["cache-control"]


def test_png_and_webp_are_accepted(client):
    assert upload(client, image_bytes("PNG"), "me.png", "image/png").status_code == 201
    assert upload(client, image_bytes("WEBP"), "me.webp", "image/webp").status_code == 201


def test_rejects_non_image_type(client):
    assert upload(client, b"hello", "notes.txt", "text/plain").status_code == 415


def test_rejects_fake_image(client):
    # A text file renamed to .jpg: the content check catches it.
    assert upload(client, b"not really a picture", "fake.jpg", "image/jpeg").status_code == 422


def test_rejects_too_large(client, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_mb", 0)  # limit of 0 MB: everything is too large
    assert upload(client, image_bytes()).status_code == 413


def test_large_photo_is_resized(client, monkeypatch):
    monkeypatch.setattr(settings, "max_image_side", 500)
    body = upload(client, image_bytes(size=(1500, 2000))).json()
    assert max(body["width"], body["height"]) == 500


def test_delete_photo(client, test_settings):
    body = upload(client, image_bytes()).json()
    assert client.delete(f"/api/uploads/{body['id']}").status_code == 204
    assert client.get(body["image_url"]).status_code == 404
    assert list((test_settings / "uploads").iterdir()) == []
