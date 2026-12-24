"""Featured looks: a hand-picked list of outfits on our models (backend/seed/featured.json).

They are generated in advance with `python -m seed.pregenerate`, so the home page can show
real AI results instantly during a demo. Looking them up uses the normal try-on cache:
the same model + pieces + engine always gives the same job chain.
"""
import json
from pathlib import Path

from sqlmodel import Session, select

from app.config import settings
from app.models import Garment, ModelPhoto, TryOnJob
from app.routers.tryon import PersonRef, find_job, person_hash, step_cache_key

FEATURED_FILE = Path(__file__).resolve().parent.parent / "seed" / "featured.json"
CUTOUTS = "cutouts"  # media subfolder; only looks on our own models go here, never user photos
ORDER = {"dress": 0, "top": 1, "bottom": 2}  # Mix & Match applies the top before the bottom


def load_outfits(session: Session) -> list[dict]:
    """The featured list with real database rows; entries naming unknown items are skipped."""
    outfits = []
    for entry in json.loads(FEATURED_FILE.read_text(encoding="utf-8")):
        model = session.exec(select(ModelPhoto).where(ModelPhoto.slug == entry["model"])).first()
        garments = [session.exec(select(Garment).where(Garment.slug == slug)).first() for slug in entry["pieces"]]
        if model and all(garments):
            garments.sort(key=lambda g: ORDER[g.category])
            outfits.append({"title": entry["title"], "stage": entry.get("stage", False), "model": model, "garments": garments})
    return outfits


def cutout_file(job_id: str) -> Path:
    """Where the transparent cut-out of a finished look is kept (made by seed.pregenerate)."""
    return settings.media_dir / CUTOUTS / f"{job_id}.webp"


def finished_chain(session: Session, model: ModelPhoto, garments: list[Garment]) -> TryOnJob | None:
    """The final job of this outfit if every step has already been generated, else None."""
    person = PersonRef(model_id=model.id)
    key, base = person_hash(session, person), None
    for garment in garments:
        key = step_cache_key(garment, key)
        job = find_job(session, person, key, base)
        if not job or job.status != "done":
            return None
        base = job
    return base
