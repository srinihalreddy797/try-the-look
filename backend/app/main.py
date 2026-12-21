"""TryTheLook API — entry point.

Run with:  uvicorn app.main:app --reload
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.db import create_db_and_tables
from app.routers import garments, model_photos


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_db_and_tables()  # make sure the tables exist when the server starts
    yield


app = FastAPI(title="TryTheLook API", version="0.2.0", lifespan=lifespan)

# Allow the React dev server to call this API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(garments.router)
app.include_router(model_photos.router)

# Serve catalogue images (garments, models). User uploads will get their own protected route in Phase 3.
settings.media_dir.mkdir(parents=True, exist_ok=True)
for folder in ("garments", "models"):
    (settings.media_dir / folder).mkdir(exist_ok=True)
    app.mount(f"/media/{folder}", StaticFiles(directory=settings.media_dir / folder), name=f"media-{folder}")


@app.get("/api/health")
def health() -> dict:
    """Simple check that the server is running."""
    return {"status": "ok", "tryon_provider": settings.tryon_provider}
