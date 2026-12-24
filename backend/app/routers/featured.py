"""Featured looks for the home page: only those already generated are returned."""
from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.db import get_session
from app.featured import CUTOUTS, cutout_file, finished_chain, load_outfits
from app.schemas import media_url

router = APIRouter(prefix="/api/featured", tags=["featured"])


@router.get("")
def featured_looks(session: Session = Depends(get_session)) -> list[dict]:
    looks = []
    for outfit in load_outfits(session):
        model, garments = outfit["model"], outfit["garments"]
        final = finished_chain(session, model, garments)
        if not final:
            continue
        looks.append({
            "title": outfit["title"],
            "job_id": final.id,
            "result_url": f"/api/tryon/{final.id}/result",
            "cutout_url": media_url(f"{CUTOUTS}/{final.id}.webp") if cutout_file(final.id).exists() else None,
            "model": {"id": model.id, "name": model.name},
            "garments": [{"id": g.id, "name": g.name, "category": g.category, "price": g.price,
                          "image_url": media_url(g.image_path)} for g in garments],
            "total_price": sum(g.price for g in garments),
        })
    return looks
