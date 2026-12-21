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
