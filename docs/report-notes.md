# TryTheLook: notes for the project report and reviews

Material to reuse in the mini-project report, slides and viva. Diagrams are in
[diagrams/](diagrams/) (PNG) and [architecture.md](architecture.md); screenshots are in
[screenshots/](screenshots/); the AI model comparison is in [comparison/](comparison/).

**Team:** Karra Srinihal Reddy, P. Akhil, G. Rohith · **Guide:** Mr. Anil Kumar · GRIET, AI&ML dept.

---

## 1. Abstract (draft)

Buying clothes online is hard because shoppers cannot see how a garment will look on a person.
TryTheLook is an interactive fashion lookbook web app that uses **AI virtual try-on** to close this gap.
Users browse a catalogue of tops, bottoms and dresses with filters, **mix and match** a top and a bottom
on realistic studio model photos, and upload a full-body photo of themselves to **see a garment on
their own body**. They can save looks and compare them side by side. The system is built with a React
frontend and a Python FastAPI backend. Try-on runs as background jobs on pretrained diffusion-based
try-on models (FASHN VTON v1.5 and IDM-VTON) hosted on free Hugging Face GPUs or run on our own laptop GPU, behind a pluggable
interface so models can be swapped or compared. Results are cached by a hash of their inputs, so a
combination is never generated twice, and user photos are handled privately and can be deleted.
A full outfit (top + bottom) is produced by chaining two try-on steps. The home page presents finished
looks as cut-out models on an interactive stage, with backgrounds removed by a human-parsing AI model.

## 2. Problem statement and objectives

**Problem:** In online shopping, a flat product photo does not show how a garment looks when worn, how
pieces look together, or how they would look on the shopper.

**Objectives**
1. Build a filterable lookbook of garments (category, colour, occasion, price).
2. Let users combine a top and a bottom on realistic (photo-style, never cartoon) model photos.
3. Let users try a garment on a photo of themselves using a pretrained AI try-on model.
4. Let users save looks and compare them.
5. Keep personal photos private: validated, not public, deletable.

**Out of scope:** exact size or fit prediction; training a new try-on model.

## 3. Modules

| Module | What it does | Main files |
|---|---|---|
| Lookbook | Garment grid with category tabs, colour swatches, occasion and price filters (filters kept in the URL) | `routers/garments.py`, `pages/Lookbook.tsx` |
| Mix & Match | Model picker + top/bottom or dress; outfit built as a chain of try-on steps | `routers/mix.py`, `pages/MixMatch.tsx` |
| Try on yourself | Photo upload → garment → background AI job → result with before/after | `routers/uploads.py`, `routers/tryon.py`, `pages/TryOn*.tsx` |
| Try-on engines | `TryOnProvider` interface; `MockProvider` (no AI), `HFSpaceProvider` (adapters per Hugging Face Space) and `LocalProvider` (our own GPU) | `app/tryon/`, `local_ai/` |
| Saved looks & compare | Save results per browser; compare up to 3 looks on price, occasion and pieces | `routers/looks.py`, `pages/Saved.tsx` |
| Home stage ("Try the Look") | Cut-out models in a row: drag, ruler, arrows or keyboard to browse; click to zoom in with hotspots on the pieces. The background is removed by the same body-part AI model the try-on uses | `components/LookStage.tsx`, `/cutout` in `local_ai/server.py` |
| Featured looks | Curated outfits generated in advance so the demo is instant | `seed/featured.json`, `seed/pregenerate.py` |

## 4. Technology choices (and why)

| Choice | Why |
|---|---|
| **React + TypeScript + Vite** | Component-based UI; TypeScript catches mistakes before running; Vite is fast in development |
| **Tailwind CSS** | Consistent design tokens (fonts, colours) for a clean "fashion magazine" look; easy responsive layouts |
| **FastAPI (Python 3.11)** | Python is where the AI tooling is; FastAPI gives automatic API docs (`/docs`), validation with Pydantic, background tasks |
| **SQLite + SQLModel** | No database server needed for a college project; SQLModel can switch to Postgres by changing one URL |
| **Hugging Face Spaces + `gradio_client`** | Free GPU ("ZeroGPU") to run large pretrained try-on models without our own GPU |
| **pytest** | Simple tests for every API route and the job flow, run without internet or GPU using the mock engine |

## 5. Key design decisions (good viva material)

1. **Background jobs and polling.** Try-on takes 30–60 s, so `POST /api/tryon` returns a `job_id`
   immediately and the page asks for its status every 1.2 s (`queued → running → done/failed`).
2. **Pluggable AI engine (strategy pattern).** One interface, `run(person, garment, category) → image`.
   Mock for development and tests, real AI for demos. Each Hugging Face Space has a small adapter, because
   each has a different API (e.g. FASHN takes `"tops"/"bottoms"/"one-pieces"`; IDM-VTON needs a text description).
3. **Content-addressed cache.** Key = SHA-256 of (person image, garment image, category, engine).
   Same inputs → same key → stored result is returned instantly. The engine name is in the key, so
   results from different models never mix.
4. **Mix & Match as a chain.** Step 1 puts the top on the model; step 2 puts the bottom on step 1's
   result. Step 2's key is built from step 1's key, so changing only the bottom re-runs only step 2.
5. **Privacy by design.** Upload content is verified (not just the file name), EXIF/GPS removed,
   photos are never in a public folder, deleting a photo deletes all results and saved looks made from it,
   and users are told when their photo is sent to an AI service.
6. **No logins (yet), but private saved looks.** Each browser creates a random id; saved looks belong to it.
7. **Local AI as a separate program.** The model needs PyTorch and stays loaded in GPU memory, so it runs in its
   own small server. The website backend stays light and can restart without reloading the model. The pose
   model runs on the CPU to save GPU memory, and a lock allows one try-on at a time.
8. **Robustness.** Timeouts (180 s online, 600 s local) with cancellation; clear messages for "GPU quota used up",
   "service busy", "Space unreachable"; jobs stuck long past the time limit are marked failed.
9. **Cut-outs from a model we already had.** The home page needs models without a background. The try-on
   pipeline already includes a human parser (an AI model that labels each pixel as background, face, top,
   trousers and so on), so we reuse it instead of adding another tool:
   - Pixels that are probably background become transparent, with soft edges so the outline is not jagged.
   - Small stray specks are removed, and the picture is cropped to the person and saved as WebP, a small
     format that supports transparency.
   - Cut-outs are made once by the setup script, so visitors never wait for them. If fewer than five are
     ready, the home page shows a simpler intro instead.
   - Only our own model photos are cut out, never photos that users upload.

## 6. Testing

61 automated backend tests (`cd backend && pytest`), all passing. None need internet or a GPU: they use the
mock engine, a fake Hugging Face Space or a fake local AI server.

| Area | Tests | Examples of what is checked |
|---|---|---|
| Lookbook API | 7 | each filter, combined filters, price range, filter options, 404 |
| Uploads | 7 | JPG/PNG/WebP accepted; text file rejected; **fake .jpg rejected**; size limit; resize; delete |
| Try-on jobs | 10 | full upload → job → poll → result flow; cache hit; validation; provider error → failed; stuck job expires; delete cascades |
| Mix & Match | 7 | top-then-bottom order; **changing only the bottom reuses step 1**; dress = one step; wrong category rejected |
| Hugging Face provider | 11 | category mapping; IDM-VTON rejects bottoms; timeout cancels; quota and daily-limit messages; Space unreachable; slow or no internet |
| Local AI provider | 8 | photos sent correctly; clear messages when it is not running, too slow, crashes or is out of GPU memory; longer time limit |
| Saved looks | 6 | save/list/delete; saving twice keeps one; **another browser can't see or delete your looks** |
| Featured, health, seed | 5 | only generated looks listed; stage cut-outs saved and offered only once made; server health; a removed garment takes its results with it |

Manual checks: every page at desktop and phone width (390 px); real AI runs end to end (see §7).

**A bug found during testing (worth mentioning):** at first, the server marked every unfinished job
as failed when it started (to clean up after crashes). But the pre-generation script runs jobs in a
*separate program*, and a server restart wrongly failed a job that was still running there. Fix: a job
counts as stuck only if it is much older than the time limit, which any program can check safely.
Covered by two tests.

**A second bug, found by looking at the pictures:** in the Sunset Maxi look, one foot disappeared from the
cut-out. We had kept only the largest connected area to remove specks, but under a long skirt a foot is
separate from the rest of the body. Fix: keep every part that is at least 0.3% of the size of the largest one.
All eight cut-outs were made again and checked by eye. Automated tests did not catch this, which shows why
image results also need a manual check.

## 7. Results

**Real AI timings (free Hugging Face ZeroGPU, FASHN VTON v1.5)**

| Run | Time |
|---|---|
| Top on a model | 34–36 s |
| Bottom on that result (Mix & Match step 2) | 34 s |
| Dress through the full app | 36–65 s |
| Full outfit (2 steps) through the app | 55–65 s |
| Same outfit again (cache) | instant |
| One garment on our own RTX 3050 laptop GPU | 81–166 s |
| One cut-out on the same GPU | about 0.2 s (first one after a pause: about 6 s) |

Result images are 576×768 (FASHN output size). The eight home page cut-outs are 22–57 KB each.

**Model comparison (FASHN VTON v1.5 vs IDM-VTON, 4 tops, same inputs):** FASHN kept small details
(buttons, collars, colours) better in 3 of 4 cases; IDM-VTON kept a flared-sleeve shape that FASHN
simplified; both took 29–39 s. FASHN is the default because only it supports bottoms and dresses.
Details and images: [comparison/README.md](comparison/README.md).

**Observed limitations**
- When the new garment is close in colour to what the model already wears, the change can be weak
  (cream chinos on a model in white jeans came out nearly white).
- Bottoms and dresses are only supported by FASHN; IDM-VTON does tops only.
- Free GPU limits: without a Hugging Face token the quota is very small; with a free account there is
  a daily limit on ZeroGPU runs (about a dozen try-ons in our testing) that resets within 24 hours.
  Hugging Face PRO raises it to 40 GPU-minutes a day. The app shows a clear message when the limit is hit.
  Running the model on our own GPU removes the limit, but takes about 2 minutes per garment.
- Results vary with the random seed. On our own GPU, the emerald gown on Amara first came out with a missing strap
  and a see-through patch, so for the featured look we generated several takes and picked the best one.
- The home page stage needs photos that show the whole person. Four of our models are cropped at the head or
  thighs in the original photo, so the eight looks on the stage share the remaining models.
- Making cut-outs needs the local AI server; the Hugging Face option does not provide them.
- Output resolution (576×768) is lower than the input photos.
- Results depend on the user's photo: full-body, front-facing, plain background works best.

## 8. Future work
- User accounts (replace the per-browser id) and sharing a look as an image.
- "What goes with this top" outfit suggestions (e.g. colour harmony rules or image embeddings).
- A more powerful GPU for faster, higher-resolution results; a job queue (e.g. Redis + worker)
  for many simultaneous users.
- Replace the academic-use sample images with a licensed catalogue before any public use.

## 9. References (check details and venues before final submission)
- FASHN AI, *FASHN VTON v1.5*, open-source virtual try-on model, Apache-2.0 (Hugging Face: `fashn-ai/fashn-vton-1.5`).
- FASHN AI, *FASHN Human Parser*, the body-part segmentation model used for the cut-outs (Hugging Face: `fashn-ai/fashn-human-parser`).
- Y. Choi et al., *Improving Diffusion Models for Authentic Virtual Try-on in the Wild* (IDM-VTON), 2024.
- Y. Xu et al., *OOTDiffusion: Outfitting Fusion based Latent Diffusion for Controllable Virtual Try-on*, 2024.
- Z. Chong et al., *CatVTON: Concatenation Is All You Need for Virtual Try-On with Diffusion Models*, 2024.
- S. Choi et al., *VITON-HD: High-Resolution Virtual Try-On via Misalignment-Aware Normalization*, CVPR 2021.
- D. Morelli et al., *Dress Code: High-Resolution Multi-Category Virtual Try-On*, 2022.
- Sample images: demo examples of the OOTDiffusion, CatVTON, IDM-VTON and FASHN Spaces; see [image-credits.md](image-credits.md).
