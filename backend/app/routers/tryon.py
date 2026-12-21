"""Try-on jobs.

AI try-on is slow (10–60 s), too long to keep a web request waiting. So:
  1. POST /api/tryon          → creates a job, starts it in the background, returns its id at once
  2. GET  /api/tryon/{id}     → the page asks every second or so: queued / running / done / failed
  3. GET  /api/tryon/{id}/result → the finished image

Results are cached: the same person photo + garment + provider is never generated twice.
"""
import hashlib
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, model_validator
from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.config import settings
from app.db import get_session
from app.images import file_hash, save_jpeg
from app.models import Garment, ModelPhoto, TryOnJob, Upload
from app.tryon import TryOnError, get_provider

router = APIRouter(prefix="/api/tryon", tags=["try-on"])


class TryOnRequest(BaseModel):
    garment_id: int
    upload_id: str | None = None  # a user's photo…
    model_id: int | None = None  # …or one of our model photos (exactly one of the two)

    @model_validator(mode="after")
    def one_person(self):
        if (self.upload_id is None) == (self.model_id is None):
            raise ValueError("Give exactly one of upload_id or model_id")
        return self


def job_out(job: TryOnJob) -> dict:
    return {
        "id": job.id,
        "status": job.status,
        "garment_id": job.garment_id,
        "upload_id": job.upload_id,
        "model_id": job.model_id,
        "provider": job.provider,
        "result_url": f"/api/tryon/{job.id}/result" if job.status == "done" else None,
        "error": job.error,
    }


@router.post("", status_code=202)
def start_tryon(req: TryOnRequest, background: BackgroundTasks, session: Session = Depends(get_session)) -> dict:
    garment = session.get(Garment, req.garment_id)
    if not garment:
        raise HTTPException(404, "Garment not found")

    if req.upload_id:
        upload = session.get(Upload, req.upload_id)
        if not upload:
            raise HTTPException(404, "Photo not found. It may have been deleted.")
        person_hash = upload.image_hash
    else:
        model = session.get(ModelPhoto, req.model_id)
        if not model:
            raise HTTPException(404, "Model not found")
        person_hash = file_hash(settings.media_dir / model.image_path)

    provider_name = settings.tryon_provider
    garment_hash = file_hash(settings.media_dir / garment.image_path)
    cache_key = hashlib.sha256(f"{person_hash}:{garment_hash}:{garment.category}:{provider_name}".encode()).hexdigest()

    # Cache: reuse a finished (or still running) job for the exact same inputs.
    # Only reuse jobs for the same uploader, so one user's photo is never linked to another's job.
    existing = session.exec(
        select(TryOnJob)
        .where(TryOnJob.cache_key == cache_key, TryOnJob.status != "failed")
        .where(TryOnJob.upload_id == req.upload_id, TryOnJob.model_id == req.model_id)
    ).first()
    if existing:
        return {**job_out(existing), "cached": True}

    job = TryOnJob(
        upload_id=req.upload_id, model_id=req.model_id, garment_id=garment.id,
        provider=provider_name, cache_key=cache_key,
    )
    session.add(job)
    session.commit()
    background.add_task(run_job, job.id, session.get_bind())
    return {**job_out(job), "cached": False}


@router.get("/{job_id}")
def get_job(job_id: str, session: Session = Depends(get_session)) -> dict:
    job = session.get(TryOnJob, job_id)
    if not job:
        raise HTTPException(404, "Try-on job not found")
    return job_out(job)


@router.get("/{job_id}/result")
def get_result(job_id: str, session: Session = Depends(get_session)):
    job = session.get(TryOnJob, job_id)
    if not job or job.status != "done" or not job.result_path:
        raise HTTPException(404, "Result not ready")
    private = job.upload_id is not None
    return FileResponse(
        settings.media_dir / job.result_path,
        headers={"Cache-Control": "private, no-store" if private else "public, max-age=86400"},
    )


def run_job(job_id: str, engine: Engine) -> None:
    """Runs in the background after POST /api/tryon has already replied."""
    with Session(engine) as session:
        job = session.get(TryOnJob, job_id)
        if not job:
            return
        job.status = "running"
        session.commit()

        try:
            garment = session.get(Garment, job.garment_id)
            if job.upload_id:
                person_path = settings.media_dir / session.get(Upload, job.upload_id).image_path
            else:
                person_path = settings.media_dir / session.get(ModelPhoto, job.model_id).image_path

            result = get_provider().run(person_path, settings.media_dir / garment.image_path, garment.category)

            job.result_path = f"results/{job.id}.jpg"
            save_jpeg(result, settings.media_dir / job.result_path)
            job.status = "done"
        except TryOnError as exc:
            job.status, job.error = "failed", str(exc)
        except Exception:  # noqa: BLE001 — never leave a job stuck in "running"
            job.status, job.error = "failed", "Something went wrong while generating the try-on. Please try again."
        job.finished_at = datetime.now(timezone.utc)
        session.commit()


def fail_interrupted_jobs(engine: Engine) -> None:
    """On startup: jobs left queued/running by a server restart will never finish, so mark them failed."""
    with Session(engine) as session:
        for job in session.exec(select(TryOnJob).where(TryOnJob.status.in_(["queued", "running"]))).all():
            job.status, job.error = "failed", "The server restarted before this finished. Please try again."
        session.commit()
