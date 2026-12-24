import json

from app import featured


def test_featured_lists_only_generated_looks(client, session, tmp_path, monkeypatch):
    # Two featured outfits from the sample data in conftest.
    config = tmp_path / "featured.json"
    config.write_text(json.dumps([
        {"title": "Casual Red", "model": "mei", "pieces": ["pink-jeans", "red-tee"]},  # order fixed to top, bottom
        {"title": "Gala", "model": "theo", "pieces": ["green-gown"]},
        {"title": "Unknown piece", "model": "mei", "pieces": ["no-such-thing"]},
    ]))
    monkeypatch.setattr(featured, "FEATURED_FILE", config)

    assert client.get("/api/featured").json() == []  # nothing generated yet

    g = {x["slug"]: x["id"] for x in client.get("/api/garments").json()}
    m = {x["name"]: x["id"] for x in client.get("/api/models").json()}
    client.post("/api/mix", json={"model_id": m["Mei"], "top_id": g["red-tee"], "bottom_id": g["pink-jeans"]})

    looks = client.get("/api/featured").json()
    assert [look["title"] for look in looks] == ["Casual Red"]
    assert [p["category"] for p in looks[0]["garments"]] == ["top", "bottom"]
    assert looks[0]["total_price"] == 799 + 1699
    assert client.get(looks[0]["result_url"]).status_code == 200


def test_featured_gives_cutout_only_once_it_exists(client, session, test_settings, tmp_path, monkeypatch):
    config = tmp_path / "featured.json"
    config.write_text(json.dumps([{"title": "Gala", "model": "mei", "pieces": ["green-gown"], "stage": True}]))
    monkeypatch.setattr(featured, "FEATURED_FILE", config)
    g = {x["slug"]: x["id"] for x in client.get("/api/garments").json()}
    m = {x["name"]: x["id"] for x in client.get("/api/models").json()}
    client.post("/api/mix", json={"model_id": m["Mei"], "dress_id": g["green-gown"]})

    look = client.get("/api/featured").json()[0]
    assert look["cutout_url"] is None

    target = featured.cutout_file(look["job_id"])
    target.parent.mkdir(parents=True)
    target.write_bytes(b"webp")
    assert client.get("/api/featured").json()[0]["cutout_url"] == f"/media/cutouts/{look['job_id']}.webp"


def test_pregenerate_cut_out_saves_file_or_explains(client, session, test_settings, monkeypatch):
    import httpx

    from app.models import TryOnJob
    from seed import pregenerate

    g = {x["slug"]: x["id"] for x in client.get("/api/garments").json()}
    m = {x["name"]: x["id"] for x in client.get("/api/models").json()}
    final = client.post("/api/mix", json={"model_id": m["Mei"], "dress_id": g["green-gown"]}).json()["final_job_id"]
    job = session.get(TryOnJob, final)

    def refuse(*args, **kwargs):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(pregenerate.httpx, "post", refuse)
    assert "is local_ai running?" in pregenerate.cut_out(job)
    assert not featured.cutout_file(job.id).exists()

    ok = httpx.Response(200, content=b"cutout", request=httpx.Request("POST", "http://local-ai/cutout"))
    monkeypatch.setattr(pregenerate.httpx, "post", lambda *args, **kwargs: ok)
    assert "cut-out made" in pregenerate.cut_out(job)
    assert featured.cutout_file(job.id).read_bytes() == b"cutout"
