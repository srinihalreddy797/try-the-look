"""Generate the featured looks in advance, so the demo shows real AI results instantly.

Run from the backend folder (uses the engine set in .env; each AI step takes ~30-60 s online, ~2 min on a laptop GPU):
    python -m seed.pregenerate

Safe to run again: finished looks are skipped. If the free GPU quota runs out, run it later
(or add HF_TOKEN to .env) and it continues where it stopped.
"""
import time

import httpx

from sqlmodel import Session

from app.db import create_db_and_tables, engine
from app.config import settings
from app.featured import cutout_file, load_outfits
from app.routers.tryon import PersonRef, find_or_create_job, person_hash, provider_label, run_job


def cut_out(job) -> str:
    """Remove the background of a finished look for the home page stage. Needs the local AI running."""
    target = cutout_file(job.id)
    if target.exists():
        return ""
    try:
        response = httpx.post(f"{settings.local_ai_url.rstrip('/')}/cutout", timeout=60, trust_env=False,
                              files={"person": (settings.media_dir / job.result_path).read_bytes()})
        response.raise_for_status()
    except httpx.HTTPError as exc:
        return f" (no cut-out: is local_ai running? {type(exc).__name__})"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(response.content)
    return ", cut-out made"


def run() -> None:
    create_db_and_tables()
    print(f"Engine: {provider_label()}\n")
    done = failed = 0
    with Session(engine) as session:
        outfits = load_outfits(session)
        for i, outfit in enumerate(outfits, 1):
            model, garments = outfit["model"], outfit["garments"]
            label = f"[{i}/{len(outfits)}] {outfit['title']}: {' + '.join(g.name for g in garments)} on {model.name}"
            person = PersonRef(model_id=model.id)
            key, base, ok = person_hash(session, person), None, True
            for garment in garments:
                job, _ = find_or_create_job(session, person, garment, key, base)
                if job.status != "done":
                    started = time.monotonic()
                    print(f"{label}\n    adding {garment.category}...", end=" ", flush=True)
                    run_job(job.id, engine)
                    session.refresh(job)
                    print(f"{job.status} in {time.monotonic() - started:.0f}s" + (f" ({job.error})" if job.error else ""))
                if job.status != "done":
                    ok = False
                    break
                key, base = job.cache_key, job
            # Failed steps are never reused by the cache, so the next run simply tries them again.
            if ok:
                done += 1
                print(f"{label}\n    ready: OK" + (cut_out(base) if outfit["stage"] else ""))
            else:
                failed += 1
    print(f"\n{done} of {len(outfits)} featured looks ready." + (f" {failed} not ready yet; run again later." if failed else ""))


if __name__ == "__main__":
    run()
