"""User photo uploads. These are personal: stored privately, served only by their secret id,
and deletable at any time (which also deletes every try-on result made from them)."""
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from app.config import settings
from app.db import get_session
from app.images import InvalidImage, file_hash, load_user_photo, save_jpeg
from app.models import Look, TryOnJob, Upload

router = APIRouter(prefix="/api/uploads", tags=["uploads"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


def upload_url(upload_id: str) -> str:
    return f"/api/uploads/{upload_id}/image"


@router.post("", status_code=201)
async def create_upload(file: UploadFile, session: Session = Depends(get_session)) -> dict:
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(415, "Please upload a JPG, PNG or WebP image.")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    data = await file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, f"Image is too large. The limit is {settings.max_upload_mb} MB.")

    try:
        img = load_user_photo(data, settings.max_image_side)
    except InvalidImage as exc:
        raise HTTPException(422, str(exc)) from exc

    upload = Upload(image_path="", image_hash="")
    upload.image_path = f"uploads/{upload.id}.jpg"
    path = settings.media_dir / upload.image_path
    save_jpeg(img, path)
    upload.image_hash = file_hash(path)
    session.add(upload)
    session.commit()
    return {"id": upload.id, "image_url": upload_url(upload.id), "width": img.width, "height": img.height}


@router.get("/{upload_id}/image")
def get_upload_image(upload_id: str, session: Session = Depends(get_session)):
    upload = session.get(Upload, upload_id)
    if not upload:
        raise HTTPException(404, "Photo not found")
    # no-store: browsers and proxies should not keep copies of personal photos
    return FileResponse(settings.media_dir / upload.image_path, headers={"Cache-Control": "private, no-store"})


@router.delete("/{upload_id}", status_code=204)
def delete_upload(upload_id: str, session: Session = Depends(get_session)) -> None:
    upload = session.get(Upload, upload_id)
    if not upload:
        raise HTTPException(404, "Photo not found")
    jobs = session.exec(select(TryOnJob).where(TryOnJob.upload_id == upload_id)).all()
    for job in jobs:
        for look in session.exec(select(Look).where(Look.job_id == job.id)).all():
            session.delete(look)  # saved looks made from this photo go too
        if job.result_path:
            (settings.media_dir / job.result_path).unlink(missing_ok=True)
        session.delete(job)
    (settings.media_dir / upload.image_path).unlink(missing_ok=True)
    session.delete(upload)
    session.commit()
