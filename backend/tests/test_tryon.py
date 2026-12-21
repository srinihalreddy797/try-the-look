from app.config import settings
from tests.test_uploads import image_bytes, upload


def first_id(client, path):
    return client.get(path).json()[0]["id"]


def start(client, **body):
    return client.post("/api/tryon", json=body)


def test_full_flow_with_user_photo(client):
    """upload → start job → poll → result, all through the MockProvider."""
    photo = upload(client, image_bytes()).json()
    garment_id = first_id(client, "/api/garments")

    res = start(client, upload_id=photo["id"], garment_id=garment_id)
    assert res.status_code == 202
    job = res.json()
    assert job["cached"] is False

    # TestClient runs background tasks before returning, so the job is already finished.
    polled = client.get(f"/api/tryon/{job['id']}").json()
    assert polled["status"] == "done"
    assert polled["provider"] == "mock"

    result = client.get(polled["result_url"])
    assert result.status_code == 200
    assert result.headers["content-type"] == "image/jpeg"


def test_tryon_on_model_photo(client):
    job = start(client, model_id=first_id(client, "/api/models"), garment_id=first_id(client, "/api/garments")).json()
    assert client.get(f"/api/tryon/{job['id']}").json()["status"] == "done"


def test_same_combo_is_cached(client):
    photo = upload(client, image_bytes()).json()
    garment_id = first_id(client, "/api/garments")
    first = start(client, upload_id=photo["id"], garment_id=garment_id).json()
    second = start(client, upload_id=photo["id"], garment_id=garment_id).json()
    assert second["cached"] is True
    assert second["id"] == first["id"]


def test_needs_exactly_one_person(client):
    garment_id = first_id(client, "/api/garments")
    assert start(client, garment_id=garment_id).status_code == 422
    assert start(client, garment_id=garment_id, upload_id="x", model_id=1).status_code == 422


def test_unknown_garment_or_photo(client):
    assert start(client, model_id=first_id(client, "/api/models"), garment_id=9999).status_code == 404
    assert start(client, upload_id="nope", garment_id=first_id(client, "/api/garments")).status_code == 404


def test_unknown_job(client):
    assert client.get("/api/tryon/does-not-exist").status_code == 404


def test_provider_error_marks_job_failed(client, monkeypatch):
    monkeypatch.setattr(settings, "tryon_provider", "hf_space")
    monkeypatch.setattr(settings, "hf_space_name", "")  # misconfigured on purpose
    job = start(client, model_id=first_id(client, "/api/models"), garment_id=first_id(client, "/api/garments")).json()
    polled = client.get(f"/api/tryon/{job['id']}").json()
    assert polled["status"] == "failed"
    assert "HF_SPACE_NAME" in polled["error"]
    assert polled["result_url"] is None


def test_deleting_photo_deletes_its_results(client, test_settings):
    photo = upload(client, image_bytes()).json()
    job = start(client, upload_id=photo["id"], garment_id=first_id(client, "/api/garments")).json()
    client.delete(f"/api/uploads/{photo['id']}")
    assert client.get(f"/api/tryon/{job['id']}").status_code == 404
    assert list((test_settings / "results").iterdir()) == []


def test_stuck_job_is_failed_and_not_reused(client, session):
    """A job left "running" long ago (e.g. the server stopped) is reported as failed, and asking
    again creates a fresh job instead of waiting on the stuck one forever."""
    from datetime import datetime, timedelta, timezone

    from app.models import TryOnJob

    model_id, garment_id = first_id(client, "/api/models"), first_id(client, "/api/garments")
    job = start(client, model_id=model_id, garment_id=garment_id).json()
    stuck = session.get(TryOnJob, job["id"])
    stuck.status = "running"
    stuck.created_at = datetime.now(timezone.utc) - timedelta(hours=2)
    session.commit()

    polled = client.get(f"/api/tryon/{job['id']}").json()
    assert polled["status"] == "failed" and "interrupted" in polled["error"]

    fresh = start(client, model_id=model_id, garment_id=garment_id).json()
    assert fresh["id"] != job["id"] and fresh["cached"] is False


def test_recent_running_job_is_left_alone(client, session):
    from app.models import TryOnJob

    job = start(client, model_id=first_id(client, "/api/models"), garment_id=first_id(client, "/api/garments")).json()
    running = session.get(TryOnJob, job["id"])
    running.status = "running"  # e.g. another program (pregenerate) is working on it right now
    session.commit()
    assert client.get(f"/api/tryon/{job['id']}").json()["status"] == "running"
