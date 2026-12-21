"""Mix & Match: dress a model (or the user's photo) in a top + a bottom, or a dress.

An outfit is a chain of ordinary try-on jobs:
    step 1: model photo  + top     → image A
    step 2: image A      + bottom  → final look
Each step is cached on its own, so changing only the bottom re-runs only step 2.
"""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import model_validator
from sqlmodel import Session

from app.db import get_session
from app.routers.tryon import (
    PersonRef, find_or_create_job, get_garment_or_404, job_out, person_hash, run_jobs,
)

router = APIRouter(prefix="/api/mix", tags=["mix & match"])


class MixRequest(PersonRef):
    top_id: int | None = None
    bottom_id: int | None = None
    dress_id: int | None = None

    @model_validator(mode="after")
    def valid_outfit(self):
        if self.dress_id and (self.top_id or self.bottom_id):
            raise ValueError("Choose a dress, or a top and/or bottom, not both")
        if not (self.dress_id or self.top_id or self.bottom_id):
            raise ValueError("Choose at least one piece")
        return self


@router.post("", status_code=202)
def start_mix(req: MixRequest, background: BackgroundTasks, session: Session = Depends(get_session)) -> dict:
    # Order matters: top first, then bottom (the bottom is drawn over the top's result).
    wanted = [("dress", req.dress_id), ("top", req.top_id), ("bottom", req.bottom_id)]
    garments = []
    for category, garment_id in wanted:
        if garment_id is None:
            continue
        garment = get_garment_or_404(session, garment_id)
        if garment.category != category:
            raise HTTPException(422, f"'{garment.name}' is not a {category}")
        garments.append(garment)

    key = person_hash(session, req)
    steps, to_run, base = [], [], None
    for garment in garments:
        job, created = find_or_create_job(session, req, garment, key, base)
        if created:
            to_run.append(job.id)
        steps.append(job)
        key, base = job.cache_key, job  # the next step starts from this step's result

    if to_run:
        background.add_task(run_jobs, to_run, session.get_bind())
    return {
        "final_job_id": steps[-1].id,
        "cached": not to_run,
        "steps": [{**job_out(j), "category": g.category} for j, g in zip(steps, garments)],
    }
