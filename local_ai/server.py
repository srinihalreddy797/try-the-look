"""Local AI server: runs FASHN VTON v1.5 on this computer's own NVIDIA GPU.

It is a separate program from the web backend because it needs big AI packages (PyTorch) and
takes a while to load. It loads the model once, then answers one try-on at a time.

    python server.py            start on http://127.0.0.1:8001 (only this computer can reach it)

Routes: GET /health · POST /try-on (person image, garment image, category) → JPEG
"""
import io
import logging
import os
import sys
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

import torch
import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image

# Folder with the model code and weights (see README.md). Kept outside the repo: it is about 10 GB.
HOME = Path(os.environ.get("LOCAL_AI_HOME") or Path(__file__).resolve().parents[2] / "local-ai")
STEPS = int(os.environ.get("LOCAL_AI_STEPS", "30"))  # fewer = faster, slightly less detail
MODEL = "fashn-vton-1.5"
CATEGORIES = {"top": "tops", "bottom": "bottoms", "dress": "one-pieces"}

log = logging.getLogger("uvicorn.error")
gpu_lock = threading.Lock()  # one try-on at a time: the GPU only has room for one
pipeline = None


def load_pipeline():
    sys.path.insert(0, str(HOME / "fashn-vton-1.5" / "src"))
    import fashn_vton.pipeline as vton

    # The body-part model normally downloads itself on first use; use our verified copy instead.
    parser_class = vton.FashnHumanParser
    vton.FashnHumanParser = lambda device: parser_class(model_id=str(HOME / "weights" / "human-parser"), device=device)
    # The pose model runs on the processor (about a second), leaving GPU memory for the main model.
    pose_class = vton.DWposeDetector
    vton.DWposeDetector = lambda checkpoints_dir, device: pose_class(checkpoints_dir=checkpoints_dir, device="cpu")
    return vton.TryOnPipeline(weights_dir=str(HOME / "weights"), device="cuda")


@asynccontextmanager
async def lifespan(_: FastAPI):
    global pipeline
    if not torch.cuda.is_available():
        raise RuntimeError("No NVIDIA GPU found. Use TRYON_PROVIDER=hf_space or mock instead.")
    pipeline = load_pipeline()
    log.info("Ready on %s", torch.cuda.get_device_name())
    yield


app = FastAPI(title="TryTheLook local AI", lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model": MODEL, "steps": STEPS, "gpu": torch.cuda.get_device_name()}


@app.post("/try-on")
def try_on(person: UploadFile = File(), garment: UploadFile = File(), category: str = Form(),
           seed: int = Form(42)) -> Response:
    """The same inputs and seed give the same picture; a different seed gives another take."""
    if category not in CATEGORIES:
        raise HTTPException(422, "category must be top, bottom or dress")
    person_image = Image.open(person.file).convert("RGB")
    garment_image = Image.open(garment.file).convert("RGB")
    with gpu_lock:
        started = time.monotonic()
        try:
            # Same settings as the Hugging Face version, so results are comparable.
            result = pipeline(person_image, garment_image, category=CATEGORIES[category], garment_photo_type="flat-lay",
                              num_timesteps=STEPS, guidance_scale=1.5, seed=seed, segmentation_free=True).images[0]
        except torch.cuda.OutOfMemoryError as exc:
            raise HTTPException(507, "The GPU ran out of memory") from exc
        finally:
            torch.cuda.empty_cache()
        log.info("%s done in %.0f s, peak GPU memory %.1f GB", category, time.monotonic() - started,
                 torch.cuda.max_memory_allocated() / 1e9)
    out = io.BytesIO()
    result.save(out, "JPEG", quality=95)
    return Response(out.getvalue(), media_type="image/jpeg")


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("LOCAL_AI_PORT", "8001")))
