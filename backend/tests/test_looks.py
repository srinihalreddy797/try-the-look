import uuid

from tests.test_uploads import image_bytes, upload

ME = {"X-Owner-Id": uuid.uuid4().hex}
SOMEONE_ELSE = {"X-Owner-Id": uuid.uuid4().hex}


def outfit(client, **pieces):
    """Run a Mix & Match on the first model and return its final job id."""
    g = {x["slug"]: x["id"] for x in client.get("/api/garments").json()}
    model_id = client.get("/api/models").json()[0]["id"]
    body = {"model_id": model_id, **{k: g[v] for k, v in pieces.items()}}
    return client.post("/api/mix", json=body).json()["final_job_id"]


def test_save_and_list_shows_pieces_and_total(client):
    job_id = outfit(client, top_id="red-tee", bottom_id="pink-jeans")
    res = client.post("/api/looks", json={"job_id": job_id}, headers=ME)
    assert res.status_code == 201
    looks = client.get("/api/looks", headers=ME).json()
    assert len(looks) == 1
    look = looks[0]
    assert [g["category"] for g in look["garments"]] == ["top", "bottom"]  # read from the job chain
    assert look["total_price"] == 799 + 1699
    assert look["person"]["kind"] == "model"
    assert look["job"]["result_url"]


def test_saving_twice_keeps_one(client):
    job_id = outfit(client, dress_id="green-gown")
    first = client.post("/api/looks", json={"job_id": job_id}, headers=ME).json()
    second = client.post("/api/looks", json={"job_id": job_id}, headers=ME).json()
    assert first["id"] == second["id"]
    assert len(client.get("/api/looks", headers=ME).json()) == 1


def test_looks_are_private_to_each_browser(client):
    look = client.post("/api/looks", json={"job_id": outfit(client, top_id="red-tee")}, headers=ME).json()
    assert client.get("/api/looks", headers=SOMEONE_ELSE).json() == []
    assert client.delete(f"/api/looks/{look['id']}", headers=SOMEONE_ELSE).status_code == 404
    assert client.delete(f"/api/looks/{look['id']}", headers=ME).status_code == 204
    assert client.get("/api/looks", headers=ME).json() == []


def test_owner_header_required_and_checked(client):
    assert client.get("/api/looks").status_code == 422
    assert client.get("/api/looks", headers={"X-Owner-Id": "bob"}).status_code == 400


def test_cannot_save_unknown_or_unfinished_job(client, session):
    from app.models import TryOnJob

    assert client.post("/api/looks", json={"job_id": "nope"}, headers=ME).status_code == 404
    pending = TryOnJob(garment_id=1, model_id=1, provider="mock", cache_key="x")  # never run
    session.add(pending)
    session.commit()
    assert client.post("/api/looks", json={"job_id": pending.id}, headers=ME).status_code == 409


def test_deleting_photo_removes_saved_looks_made_from_it(client):
    photo = upload(client, image_bytes()).json()
    g = {x["slug"]: x["id"] for x in client.get("/api/garments").json()}
    job = client.post("/api/tryon", json={"upload_id": photo["id"], "garment_id": g["red-tee"]}).json()
    client.post("/api/looks", json={"job_id": job["id"]}, headers=ME)
    client.delete(f"/api/uploads/{photo['id']}")
    assert client.get("/api/looks", headers=ME).json() == []
