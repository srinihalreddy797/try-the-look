"""Realistic model photos used for Mix & Match."""
from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.db import get_session
from app.models import ModelPhoto
from app.schemas import ModelPhotoOut, media_url

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("", response_model=list[ModelPhotoOut])
def list_models(gender: str | None = None, session: Session = Depends(get_session)):
    query = select(ModelPhoto)
    if gender:
        query = query.where(ModelPhoto.gender == gender)
    return [
        ModelPhotoOut(**m.model_dump(exclude={"image_path", "source", "license"}), image_url=media_url(m.image_path))
        for m in session.exec(query.order_by(ModelPhoto.id)).all()
    ]
