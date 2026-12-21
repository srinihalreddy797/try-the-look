"""Compare AI try-on models on the same inputs, for the project report.

Run from the backend folder:
    python -m tools.compare_models

For each test case (a model photo + a top) it runs every engine in ENGINES, records the time,
and saves the pictures to docs/comparison/. It also builds docs/comparison/comparison-grid.jpg
(input | garment | one column per engine) and results.json.

Safe to run again: finished results are skipped. Failed ones (e.g. free GPU quota used up)
are retried on the next run.
"""
import json
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.config import settings
from app.tryon.base import TryOnError
from app.tryon.hf_space import HFSpaceProvider

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "comparison"

ENGINES = {"FASHN VTON v1.5": "fashn-ai/fashn-vton-1.5", "IDM-VTON": "yisol/IDM-VTON"}

# Tops only: IDM-VTON cannot do bottoms or dresses. Chosen to cover different difficulties.
CASES = [
    {"id": "1-cami", "model": "mei", "garment": "sunshine-crop-cami", "challenge": "Thin straps, crop length, buttons"},
    {"id": "2-polo", "model": "malik", "garment": "colour-block-polo", "challenge": "Collar and colour blocks on a man"},
    {"id": "3-blouse", "model": "sofia", "garment": "blush-chiffon-blouse", "challenge": "Sheer fabric, long flared sleeves"},
    {"id": "4-stripes", "model": "theo", "garment": "breton-stripe-tee", "challenge": "Regular stripes must follow the body"},
]


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    results_file = OUT / "results.json"
    results = json.loads(results_file.read_text()) if results_file.exists() else {}

    for case in CASES:
        person = settings.media_dir / "models" / f"{case['model']}.jpg"
        garment = settings.media_dir / "garments" / f"{case['garment']}.jpg"
        for engine, space in ENGINES.items():
            key = f"{case['id']}|{engine}"
            out_file = OUT / f"{case['id']}-{space.split('/')[0]}.jpg"
            if results.get(key, {}).get("ok") and out_file.exists():
                continue
            print(f"{case['id']} on {engine}...", end=" ", flush=True)
            started = time.monotonic()
            try:
                img = HFSpaceProvider(space, settings.hf_token, settings.tryon_timeout_seconds).run(person, garment, "top")
                img.save(out_file, quality=92)
                results[key] = {"ok": True, "seconds": round(time.monotonic() - started, 1), "size": list(img.size)}
                print(f"OK in {results[key]['seconds']}s")
            except TryOnError as exc:
                results[key] = {"ok": False, "error": str(exc)}
                print(f"failed: {exc}")
            results_file.write_text(json.dumps(results, indent=2))

    make_grid(results)
    ok = sum(1 for r in results.values() if r.get("ok"))
    print(f"\n{ok} of {len(CASES) * len(ENGINES)} results ready. Grid: {OUT / 'comparison-grid.jpg'}")


def make_grid(results: dict) -> None:
    """Rows = test cases; columns = person, garment, then each engine's result."""
    cell_w, cell_h, header = 300, 400, 44
    columns = ["Input photo", "Garment", *ENGINES]
    grid = Image.new("RGB", (cell_w * len(columns), header + cell_h * len(CASES)), "white")
    draw = ImageDraw.Draw(grid)
    font = ImageFont.load_default(size=20)
    for c, title in enumerate(columns):
        draw.text((c * cell_w + 12, 12), title, fill="black", font=font)

    for r, case in enumerate(CASES):
        tiles = [
            settings.media_dir / "models" / f"{case['model']}.jpg",
            settings.media_dir / "garments" / f"{case['garment']}.jpg",
            *[OUT / f"{case['id']}-{space.split('/')[0]}.jpg" for space in ENGINES.values()],
        ]
        for c, path in enumerate(tiles):
            x, y = c * cell_w, header + r * cell_h
            if path.exists():
                img = Image.open(path).convert("RGB")
                img.thumbnail((cell_w - 8, cell_h - 30))
                grid.paste(img, (x + (cell_w - img.width) // 2, y + 4))
            else:
                draw.text((x + 12, y + cell_h // 2), "not run yet", fill="grey", font=font)
            if c >= 2:
                res = results.get(f"{case['id']}|{columns[c]}", {})
                label = f"{res['seconds']} s" if res.get("ok") else ""
                draw.text((x + 12, y + cell_h - 24), label, fill="black", font=font)
    grid.save(OUT / "comparison-grid.jpg", quality=88)


if __name__ == "__main__":
    run()
