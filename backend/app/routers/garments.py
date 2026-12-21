"""Lookbook API: list garments with filters."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, func, select

from app.db import get_session
from app.models import Garment
from app.schemas import FilterOptions, GarmentOut, media_url

router = APIRouter(prefix="/api/garments", tags=["garments"])


def to_out(g: Garment) -> GarmentOut:
    return GarmentOut(**g.model_dump(exclude={"image_path", "source", "license"}), image_url=media_url(g.image_path))


@router.get("", response_model=list[GarmentOut])
def list_garments(
    category: str | None = None,
    colour: str | None = None,
    occasion: str | None = None,
    min_price: int | None = Query(None, ge=0),
    max_price: int | None = Query(None, ge=0),
    session: Session = Depends(get_session),
):
    """All garments, optionally filtered. Every filter is optional and they combine with AND."""
    query = select(Garment)
    if category:
        query = query.where(Garment.category == category)
    if colour:
        query = query.where(Garment.colour == colour)
    if occasion:
        query = query.where(Garment.occasion == occasion)
    if min_price is not None:
        query = query.where(Garment.price >= min_price)
    if max_price is not None:
        query = query.where(Garment.price <= max_price)
    return [to_out(g) for g in session.exec(query.order_by(Garment.id)).all()]


@router.get("/filters", response_model=FilterOptions)
def filter_options(session: Session = Depends(get_session)):
    """The values the lookbook filter bar can offer, read from the data itself."""

    def distinct(column) -> list[str]:
        return sorted(session.exec(select(column).distinct()).all())

    lo, hi = session.exec(select(func.min(Garment.price), func.max(Garment.price))).one()
    return FilterOptions(
        categories=distinct(Garment.category),
        colours=distinct(Garment.colour),
        occasions=distinct(Garment.occasion),
        min_price=lo or 0,
        max_price=hi or 0,
    )


@router.get("/{garment_id}", response_model=GarmentOut)
def get_garment(garment_id: int, session: Session = Depends(get_session)):
    garment = session.get(Garment, garment_id)
    if not garment:
        raise HTTPException(status_code=404, detail="Garment not found")
    return to_out(garment)
