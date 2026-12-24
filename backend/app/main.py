"""TryTheLook API — entry point.

Run with:  uvicorn app.main:app --reload
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.db import create_db_and_tables
from app.tryon import provider_label
from app.routers import featured, garments, looks, mix, model_photos, tryon, uploads


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_db_and_tables()  # make sure the tables exist when the server starts
    yield


app = FastAPI(title="TryTheLook API", version="0.7.0", lifespan=lifespan)

# Allow the React dev server to call this API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(garments.router)
app.include_router(model_photos.router)
app.include_router(uploads.router)
app.include_router(tryon.router)
app.include_router(mix.router)
app.include_router(looks.router)
app.include_router(featured.router)

# Serve catalogue images and cut-outs of our own models publicly. User uploads and try-on results are NOT mounted here:
# they are only reachable through /api/uploads/{id} and /api/tryon/{id} with their secret ids.
settings.media_dir.mkdir(parents=True, exist_ok=True)
for folder in ("garments", "models", "cutouts"):
    (settings.media_dir / folder).mkdir(exist_ok=True)
    app.mount(f"/media/{folder}", StaticFiles(directory=settings.media_dir / folder), name=f"media-{folder}")


@app.get("/api/health")
def health() -> dict:
    """Simple check that the server is running."""
    return {"status": "ok", "tryon_provider": provider_label()}
