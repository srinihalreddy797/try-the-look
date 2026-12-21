# AI try-on model comparison: FASHN VTON v1.5 vs IDM-VTON

Both models were given **the same model photo and the same garment photo** (tops only, because
IDM-VTON cannot do bottoms or dresses), through the same `HFSpaceProvider` code, on free
Hugging Face ZeroGPU. Re-run or complete it with:

```bash
cd backend
python -m tools.compare_models     # skips finished results; retries failed ones
```

![Comparison grid](comparison-grid.jpg)

Close-ups (left: FASHN VTON v1.5, right: IDM-VTON):

![Close-ups](closeups.jpg)

## Results so far

| Case | Challenge | FASHN VTON v1.5 | IDM-VTON |
|---|---|---|---|
| 1 · Crop cami on Mei | thin straps, crop length, buttons | 37.0 s · **3 buttons as in the product**, correct crop length, colour matches | 38.7 s · **4 buttons (one invented)**, stray brown mark on the stomach, paler yellow |
| 2 · Colour-block polo on Malik | collar, two-colour blocks, menswear | 29.9 s · collar, placket and colour-block line match the product | 28.7 s · good overall; collar shows a darker inner band not on the product, placket buttons mostly missing |
| 3 · Chiffon blouse on Sofia | sheer fabric, long flared sleeves | not run yet (free GPU quota) | not run yet |
| 4 · Breton stripe tee on Theo | stripes must follow the body | not run yet | not run yet |

Timing note: FASHN results for cases 1–2 were produced earlier inside the app with identical
inputs (same photo, garment and settings) and reused from its cache; their time is the job's
duration as recorded by the app.

## Summary

| | FASHN VTON v1.5 | IDM-VTON |
|---|---|---|
| Garment types | tops, **bottoms, dresses** | tops only |
| Detail fidelity (buttons, colour, length) | better in our tests | invents or drops small details |
| Keeps face, body, other clothes | yes | yes |
| Output size | 576 × 768 | **768 × 1024** |
| Time on free GPU | ~30–37 s | ~29–39 s |
| Extra input needed | none | a short text description of the garment |
| Licence | Apache-2.0 | CC BY-NC-SA 4.0 |

**Conclusion:** FASHN VTON v1.5 is the default engine in TryTheLook: it is the only one that supports
bottoms and dresses (required for Mix & Match) and it reproduced garment details more faithfully in
our tests. IDM-VTON gives higher-resolution output and remains available by setting
`HF_SPACE_NAME=yisol/IDM-VTON` in `.env`.

*With only 2 complete cases this is a small, qualitative comparison; run the script again (ideally
with `HF_TOKEN` set) to fill in cases 3–4 before the final report.*

All raw numbers are in [results.json](results.json). Sample images: see [../image-credits.md](../image-credits.md).
