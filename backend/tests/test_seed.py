from sqlmodel import select

from app.models import Garment, Look, TryOnJob
from seed.seed import remove_dropped_garments


def test_dropped_garment_is_removed_with_its_results(client, session):
    """A garment taken out of catalog.json disappears, along with try-ons and saved looks that used it."""
    g = {x["slug"]: x["id"] for x in client.get("/api/garments").json()}
    model_id = client.get("/api/models").json()[0]["id"]
    final = client.post("/api/mix", json={"model_id": model_id, "top_id": g["red-tee"], "bottom_id": g["pink-jeans"]}).json()
    session.add(Look(owner="0" * 32, job_id=final["final_job_id"]))
    session.commit()

    removed = remove_dropped_garments(session, keep={"navy-polo", "pink-jeans", "green-gown"})
    session.commit()

    assert removed == ["red-tee"]
    assert "red-tee" not in {x["slug"] for x in client.get("/api/garments").json()}
    # the top step and the bottom step built on it are both gone, and so is the saved look
    assert session.get(TryOnJob, final["steps"][0]["id"]) is None
    assert session.get(TryOnJob, final["final_job_id"]) is None
    assert session.exec(select(Look)).all() == []
    assert session.exec(select(Garment).where(Garment.slug == "pink-jeans")).first()
