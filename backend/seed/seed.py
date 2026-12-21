"""Load the sample catalogue into the database and media folder.

Run from the backend folder:  python -m seed.seed
Safe to run again: existing items (matched by slug) are updated, not duplicated.
"""
import json
import shutil
from pathlib import Path

from sqlmodel import Session, select

from app.config import settings
from app.db import create_db_and_tables, engine
from app.models import Garment, ModelPhoto

SEED_DIR = Path(__file__).resolve().parent


def upsert(session: Session, table, slug: str, values: dict) -> None:
    row = session.exec(select(table).where(table.slug == slug)).first()
    if row is None:
        session.add(table(slug=slug, **values))
    else:
        for key, value in values.items():
            setattr(row, key, value)


def run() -> None:
    create_db_and_tables()
    catalog = json.loads((SEED_DIR / "catalog.json").read_text(encoding="utf-8"))

    with Session(engine) as session:
        for m in catalog["models"]:
            copy_image(m["image"])
            upsert(session, ModelPhoto, m["slug"], {
                "name": m["name"], "gender": m["gender"], "image_path": m["image"],
                "source": m["source"], "license": m["license"],
            })
        for g in catalog["garments"]:
            copy_image(g["image"])
            upsert(session, Garment, g["slug"], {
                "name": g["name"], "category": g["category"], "colour": g["colour"],
                "occasion": g["occasion"], "price": g["price"], "image_path": g["image"],
                "source": g["source"], "license": g["license"],
            })
        session.commit()
    print(f"Seeded {len(catalog['models'])} models and {len(catalog['garments'])} garments.")


def copy_image(relative: str) -> None:
    dest = settings.media_dir / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SEED_DIR / "images" / relative, dest)


if __name__ == "__main__":
    run()
