from PIL import Image

from app.models import Garment
from tests.test_uploads import image_bytes, upload


def ids(client):
    """Look up the sample garments from conftest by slug."""
    by_slug = {g["slug"]: g["id"] for g in client.get("/api/garments").json()}
    model_id = client.get("/api/models").json()[0]["id"]
    return by_slug, model_id


def test_top_and_bottom_runs_two_steps_in_order(client):
    g, model_id = ids(client)
    res = client.post("/api/mix", json={"model_id": model_id, "top_id": g["red-tee"], "bottom_id": g["pink-jeans"]})
    assert res.status_code == 202
    body = res.json()
    step1, step2 = body["steps"]
    assert [step1["category"], step2["category"]] == ["top", "bottom"]
    assert step2["base_job_id"] == step1["id"]  # bottom is applied on top's result
    assert body["final_job_id"] == step2["id"]

    final = client.get(f"/api/tryon/{step2['id']}").json()
    assert final["status"] == "done"
    assert client.get(final["result_url"]).status_code == 200


def test_changing_only_bottom_reuses_step_one(client):
    g, model_id = ids(client)
    first = client.post("/api/mix", json={"model_id": model_id, "top_id": g["red-tee"], "bottom_id": g["pink-jeans"]}).json()
    # Same outfit again: everything cached
    again = client.post("/api/mix", json={"model_id": model_id, "top_id": g["red-tee"], "bottom_id": g["pink-jeans"]}).json()
    assert again["cached"] is True and again["final_job_id"] == first["final_job_id"]


def test_new_bottom_only_reruns_step_two(client, session, test_settings):
    g, model_id = ids(client)
    Image.new("RGB", (60, 80), "black").save(test_settings / "garments/black-skirt.jpg")
    session.add(Garment(slug="black-skirt", name="Black Skirt", category="bottom", colour="black", occasion="party",
                        price=999, image_path="garments/black-skirt.jpg", source="t", license="t"))
    session.commit()
    g, _ = ids(client)
    first = client.post("/api/mix", json={"model_id": model_id, "top_id": g["red-tee"], "bottom_id": g["pink-jeans"]}).json()
    second = client.post("/api/mix", json={"model_id": model_id, "top_id": g["red-tee"], "bottom_id": g["black-skirt"]}).json()
    assert second["steps"][0]["id"] == first["steps"][0]["id"]  # top step reused
    assert second["steps"][1]["id"] != first["steps"][1]["id"]  # new bottom step


def test_dress_is_one_step(client):
    g, model_id = ids(client)
    body = client.post("/api/mix", json={"model_id": model_id, "dress_id": g["green-gown"]}).json()
    assert len(body["steps"]) == 1


def test_top_only_is_allowed(client):
    g, model_id = ids(client)
    assert len(client.post("/api/mix", json={"model_id": model_id, "top_id": g["red-tee"]}).json()["steps"]) == 1


def test_invalid_outfits(client):
    g, model_id = ids(client)
    assert client.post("/api/mix", json={"model_id": model_id}).status_code == 422
    assert client.post("/api/mix", json={"model_id": model_id, "dress_id": g["green-gown"], "top_id": g["red-tee"]}).status_code == 422
    # a bottom sent as the top
    assert client.post("/api/mix", json={"model_id": model_id, "top_id": g["pink-jeans"]}).status_code == 422


def test_mix_on_user_photo_is_deleted_with_photo(client, test_settings):
    g, _ = ids(client)
    photo = upload(client, image_bytes()).json()
    body = client.post("/api/mix", json={"upload_id": photo["id"], "top_id": g["red-tee"], "bottom_id": g["pink-jeans"]}).json()
    client.delete(f"/api/uploads/{photo['id']}")
    for step in body["steps"]:
        assert client.get(f"/api/tryon/{step['id']}").status_code == 404
    assert list((test_settings / "results").iterdir()) == []
