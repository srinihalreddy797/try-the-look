# AI try-on model comparison: FASHN VTON v1.5 vs IDM-VTON

Both models were given **the same model photo and the same garment photo** (tops only, because
IDM-VTON cannot do bottoms or dresses), through the same `HFSpaceProvider` code, on free
Hugging Face ZeroGPU. Re-run or complete it with:

```bash
cd backend
python -m tools.compare_models     # skips finished results; retries failed ones
```

![Comparison grid](comparison-grid.jpg)

Close-ups, cases 1–2 (left: FASHN VTON v1.5, right: IDM-VTON):

![Close-ups cases 1-2](closeups.jpg)

Cases 3–4 (left to right: garment, FASHN VTON v1.5, IDM-VTON):

![Close-ups cases 3-4](closeups-cases-3-4.jpg)

## Results

| Case | Challenge | FASHN VTON v1.5 | IDM-VTON |
|---|---|---|---|
| 1 · Crop cami on Mei | thin straps, crop length, buttons | 37.0 s · **3 buttons as in the product**, correct crop length, colour matches | 38.7 s · **4 buttons (one invented)**, stray brown mark on the stomach, paler yellow |
| 2 · Colour-block polo on Malik | collar, two-colour blocks, menswear | 29.9 s · collar, placket and colour-block line match the product | 28.7 s · good overall; collar shows a darker inner band not on the product, placket buttons mostly missing |
| 3 · Chiffon blouse on Sofia | sheer fabric, long flared sleeves | 36.6 s · colour and V-neck right, but **long bell sleeves became short elbow sleeves** | 36.6 s · **keeps the wide flared sleeves** and the sheer, layered look; closest to the product |
| 4 · Breton stripe tee on Theo | stripes must follow the body | 31.3 s · stripes follow the body, yellow neckline and bright yellow cuffs kept | 37.3 s · stripes follow the body, yellow neckline kept; cuffs a duller mustard |

Timing note: FASHN results for cases 1–2 were produced earlier inside the app with identical
inputs (same photo, garment and settings) and reused from its cache; their time is the job's
duration as recorded by the app.

## Summary

| | FASHN VTON v1.5 | IDM-VTON |
|---|---|---|
| Garment types | tops, **bottoms, dresses** | tops only |
| Small details (buttons, collar, colours) | better (cases 1, 2, 4) | invented a button, odd collar band |
| Garment shape (sleeves, silhouette) | lost the flared sleeves in case 3 | better: kept flared sleeves (case 3) |
| Keeps face, body, other clothes | yes | yes |
| Output size | 576 × 768 | **768 × 1024** |
| Time on free GPU | 30–37 s | 29–39 s |
| Extra input needed | none | a short text description of the garment |
| Licence | Apache-2.0 | CC BY-NC-SA 4.0 |

**Conclusion:** neither model wins every case. FASHN VTON v1.5 kept small details (buttons, collars,
colours) more faithfully in 3 of 4 cases, while IDM-VTON kept an unusual garment shape (long flared
sleeves) that FASHN simplified. Speed is the same. FASHN stays the default engine in TryTheLook because
it is the only one that supports **bottoms and dresses**, which Mix & Match needs. IDM-VTON gives
higher-resolution output and remains available for tops by setting `HF_SPACE_NAME=yisol/IDM-VTON` in `.env`.

*This is a small, qualitative comparison (4 cases, judged by eye). A larger study would use more garments
and a measured score, for example asking several people to rate results without knowing which model
made them.*

All raw numbers are in [results.json](results.json). Sample images: see [../image-credits.md](../image-credits.md).
