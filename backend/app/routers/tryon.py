"""Try-on jobs.

AI try-on is slow (10–60 s), too long to keep a web request waiting. So:
  1. POST /api/tryon          → creates a job, starts it in the background, returns its id at once
  2. GET  /api/tryon/{id}     → the page asks every second or so: queued / running / done / failed
  3. GET  /api/tryon/{id}/result → the finished image

Results are cached: the same person photo + garment + provider is never generated twice.
"""
import hashlib
import time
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
from app.tryon import TryOnError, get_provider, provider_label

router = APIRouter(prefix="/api/tryon", tags=["try-on"])

ACTIVE = ("queued", "running")


class PersonRef(BaseModel):
    """Who to dress: a user's uploaded photo or one of our model photos (exactly one)."""

    upload_id: str | None = None
    model_id: int | None = None

    @model_validator(mode="after")
    def one_person(self):
        if (self.upload_id is None) == (self.model_id is None):
            raise ValueError("Give exactly one of upload_id or model_id")
        return self


class TryOnRequest(PersonRef):
    garment_id: int


def job_out(job: TryOnJob) -> dict:
    return {
        "id": job.id,
        "status": job.status,
        "garment_id": job.garment_id,
        "upload_id": job.upload_id,
        "model_id": job.model_id,
        "base_job_id": job.base_job_id,
        "provider": job.provider,
        "result_url": f"/api/tryon/{job.id}/result" if job.status == "done" else None,
        "error": job.error,
    }


# ---------- shared helpers (also used by Mix & Match) ----------

def get_garment_or_404(session: Session, garment_id: int) -> Garment:
    garment = session.get(Garment, garment_id)
    if not garment:
        raise HTTPException(404, "Garment not found")
    return garment


def person_hash(session: Session, person: PersonRef) -> str:
    """Fingerprint of the starting photo, used in the cache key. Also checks the person exists."""
    if person.upload_id:
        upload = session.get(Upload, person.upload_id)
        if not upload:
            raise HTTPException(404, "Photo not found. It may have been deleted.")
        return upload.image_hash
    model = session.get(ModelPhoto, person.model_id)
    if not model:
        raise HTTPException(404, "Model not found")
    return file_hash(settings.media_dir / model.image_path)


def step_cache_key(garment: Garment, input_key: str) -> str:
    """Fingerprint of one try-on step: the photo going in + the garment + the AI engine."""
    garment_hash = file_hash(settings.media_dir / garment.image_path)
    return hashlib.sha256(f"{input_key}:{garment_hash}:{garment.category}:{provider_label()}".encode()).hexdigest()


def find_job(session: Session, person: PersonRef, cache_key: str, base: TryOnJob | None) -> TryOnJob | None:
    """An existing finished or in-progress job for exactly these inputs. Only for the same owner,
    so one user's photo is never linked to another user's job."""
    candidates = session.exec(
        select(TryOnJob).where(
            TryOnJob.cache_key == cache_key,
            TryOnJob.status != "failed",
            TryOnJob.upload_id == person.upload_id,
            TryOnJob.model_id == person.model_id,
            TryOnJob.base_job_id == (base.id if base else None),
        )
    ).all()
    # Never reuse a job that got stuck; a fresh one will be created instead.
    return next((j for j in candidates if expire_if_stuck(session, j).status != "failed"), None)


def find_or_create_job(
    session: Session, person: PersonRef, garment: Garment, input_key: str, base: TryOnJob | None = None
) -> tuple[TryOnJob, bool]:
    """Return (job, created). input_key fingerprints the photo going in: the person's photo,
    or for a later Mix & Match step, the cache key of the step before (same chain → same key)."""
    cache_key = step_cache_key(garment, input_key)
    existing = find_job(session, person, cache_key, base)
    if existing:
        return existing, False

    job = TryOnJob(
        upload_id=person.upload_id, model_id=person.model_id, garment_id=garment.id,
        base_job_id=base.id if base else None, provider=provider_label(), cache_key=cache_key,
    )
    session.add(job)
    session.commit()
    return job, True


# ---------- routes ----------

@router.post("", status_code=202)
def start_tryon(req: TryOnRequest, background: BackgroundTasks, session: Session = Depends(get_session)) -> dict:
    garment = get_garment_or_404(session, req.garment_id)
    job, created = find_or_create_job(session, req, garment, person_hash(session, req))
    if created:
        background.add_task(run_jobs, [job.id], session.get_bind())
    return {**job_out(job), "cached": not created}


@router.get("/{job_id}")
def get_job(job_id: str, session: Session = Depends(get_session)) -> dict:
    job = session.get(TryOnJob, job_id)
    if not job:
        raise HTTPException(404, "Try-on job not found")
    return job_out(expire_if_stuck(session, job))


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


# ---------- background work ----------

def run_jobs(job_ids: list[str], engine: Engine) -> None:
    """Run jobs one after another (Mix & Match steps must go in order). Skips ones already done."""
    for job_id in job_ids:
        run_job(job_id, engine)


def run_job(job_id: str, engine: Engine) -> None:
    """Runs in the background after the request has already replied."""
    with Session(engine) as session:
        job = session.get(TryOnJob, job_id)
        if not job or job.status != "queued":
            return  # already handled (e.g. a cached step reused by another request)
        job.status = "running"
        session.commit()

        try:
            garment = session.get(Garment, job.garment_id)
            result = get_provider().run(person_image_path(session, job), settings.media_dir / garment.image_path, garment.category)
            job.result_path = f"results/{job.id}.jpg"
            save_jpeg(result, settings.media_dir / job.result_path)
            job.status, job.error = "done", None
        except TryOnError as exc:
            job.status, job.error = "failed", str(exc)
        except Exception:  # noqa: BLE001 — never leave a job stuck in "running"
            job.status, job.error = "failed", "Something went wrong while generating the try-on. Please try again."
        job.finished_at = datetime.now(timezone.utc)
        session.commit()


def person_image_path(session: Session, job: TryOnJob):
    if job.base_job_id:
        base = wait_for(session, job.base_job_id)
        if base.status != "done":
            raise TryOnError("The previous step of this outfit failed, so this step could not run.")
        return settings.media_dir / base.result_path
    if job.upload_id:
        return settings.media_dir / session.get(Upload, job.upload_id).image_path
    return settings.media_dir / session.get(ModelPhoto, job.model_id).image_path


def wait_for(session: Session, job_id: str, timeout_s: float = 600) -> TryOnJob:
    """A reused earlier step might still be running in another request's background task."""
    deadline = time.monotonic() + timeout_s
    while True:
        job = session.get(TryOnJob, job_id)
        session.refresh(job)
        if job.status not in ACTIVE or time.monotonic() > deadline:
            return job
        time.sleep(0.5)


def expire_if_stuck(session: Session, job: TryOnJob) -> TryOnJob:
    """A job still "queued"/"running" long after the time limit was lost (e.g. the server stopped
    mid-way), so mark it failed. Checking the job's age is safe even when several programs share
    the database (the web server and the pregenerate script), unlike a sweep at startup."""
    if job.status in ACTIVE:
        created = job.created_at if job.created_at.tzinfo else job.created_at.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - created).total_seconds()
        if age > settings.active_timeout_seconds * 2 + 120:  # chains can wait for an earlier step
            job.status, job.error = "failed", "This try-on was interrupted. Please try again."
            job.finished_at = datetime.now(timezone.utc)
            session.commit()
    return job
