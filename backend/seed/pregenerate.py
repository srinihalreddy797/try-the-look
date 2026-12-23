"""Generate the featured looks in advance, so the demo shows real AI results instantly.

Run from the backend folder (uses the engine set in .env; each AI step takes ~30-60 s online, ~2 min on a laptop GPU):
    python -m seed.pregenerate

Safe to run again: finished looks are skipped. If the free GPU quota runs out, run it later
(or add HF_TOKEN to .env) and it continues where it stopped.
"""
import time

from sqlmodel import Session

from app.db import create_db_and_tables, engine
from app.featured import load_outfits
from app.routers.tryon import PersonRef, find_or_create_job, person_hash, provider_label, run_job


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
                print(f"{label}\n    ready: OK")
            else:
                failed += 1
    print(f"\n{done} of {len(outfits)} featured looks ready." + (f" {failed} not ready yet; run again later." if failed else ""))


if __name__ == "__main__":
    run()
