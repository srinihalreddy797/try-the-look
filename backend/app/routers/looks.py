"""Saved looks ("favourites") and the data the compare view needs."""
import re

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlmodel import Session, select

from app.db import get_session
from app.models import Garment, Look, ModelPhoto, TryOnJob
from app.schemas import media_url
from app.routers.tryon import job_out

router = APIRouter(prefix="/api/looks", tags=["saved looks"])

OWNER_PATTERN = re.compile(r"^[0-9a-fA-F-]{32,36}$")


def owner_id(x_owner_id: str = Header(..., description="Random id this browser created for itself")) -> str:
    if not OWNER_PATTERN.match(x_owner_id):
        raise HTTPException(400, "X-Owner-Id must be a UUID")
    return x_owner_id.lower()


def chain(session: Session, job: TryOnJob) -> list[TryOnJob]:
    """All steps that built this result, first step first (e.g. [top step, bottom step])."""
    steps = [job]
    while steps[0].base_job_id:
        steps.insert(0, session.get(TryOnJob, steps[0].base_job_id))
    return steps


def look_out(session: Session, look: Look) -> dict:
    job = session.get(TryOnJob, look.job_id)
    steps = chain(session, job)
    garments = [session.get(Garment, s.garment_id) for s in steps]

    if job.model_id:
        model = session.get(ModelPhoto, job.model_id)
        person = {"kind": "model", "id": model.id, "name": model.name, "image_url": media_url(model.image_path)}
    else:
        person = {"kind": "upload", "id": job.upload_id, "name": "You", "image_url": f"/api/uploads/{job.upload_id}/image"}

    names = " + ".join(g.name for g in garments)
    return {
        "id": look.id,
        "name": f"{names} on {person['name']}" if person["kind"] == "model" else names,
        "created_at": look.created_at,
        "job": job_out(job),
        "person": person,
        "garments": [
            {"id": g.id, "name": g.name, "category": g.category, "colour": g.colour,
             "occasion": g.occasion, "price": g.price, "image_url": media_url(g.image_path)}
            for g in garments
        ],
        "total_price": sum(g.price for g in garments),
    }


@router.get("")
def list_looks(owner: str = Depends(owner_id), session: Session = Depends(get_session)) -> list[dict]:
    looks = session.exec(select(Look).where(Look.owner == owner).order_by(Look.created_at.desc())).all()
    return [look_out(session, look) for look in looks]


@router.post("", status_code=201)
def save_look(body: dict, owner: str = Depends(owner_id), session: Session = Depends(get_session)) -> dict:
    job = session.get(TryOnJob, str(body.get("job_id", "")))
    if not job:
        raise HTTPException(404, "Try-on not found")
    if job.status != "done":
        raise HTTPException(409, "Only finished looks can be saved")

    # Saving the same result twice keeps one copy.
    existing = session.exec(select(Look).where(Look.owner == owner, Look.job_id == job.id)).first()
    if existing:
        return look_out(session, existing)

    look = Look(owner=owner, job_id=job.id)
    session.add(look)
    session.commit()
    return look_out(session, look)


@router.delete("/{look_id}", status_code=204)
def delete_look(look_id: str, owner: str = Depends(owner_id), session: Session = Depends(get_session)) -> None:
    look = session.get(Look, look_id)
    # Someone else's look answers "not found", so ids can't be probed.
    if not look or look.owner != owner:
        raise HTTPException(404, "Look not found")
    session.delete(look)
    session.commit()
