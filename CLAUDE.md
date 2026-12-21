# TryTheLook — project guide for Claude Code

## What we are building
TryTheLook is an interactive fashion lookbook web app (college mini project, GRIET, AI&ML dept).
Users browse outfits worn by **realistic, photo-style models** (never cartoon or animated-looking),
mix and match tops and bottoms on a chosen model, and use **AI virtual try-on** to see a garment
on a photo of themselves. Exact size/fit prediction is out of scope.

Team: Karra Srinihal Reddy, P. Akhil, G. Rohith. Guide: Mr. Anil Kumar.

## Core features (in priority order)
1. **Lookbook** — grid of garments (tops, bottoms, dresses) with filters (category, colour, occasion, price).
2. **Mix & Match** — pick a model photo + a top + a bottom → show the combined look on the realistic model.
   Implemented by running try-on on the model photo (top first, then bottom) and caching the result.
3. **Try on yourself** — user uploads a full-body, front-facing photo → choose a garment → AI try-on result.
4. **Saved looks** — user can save/favourite looks and compare them side by side.
5. **Nice-to-have (later)** — outfit suggestions ("what goes with this top"), share a look as an image.

## Tech stack
- **Frontend:** React + Vite + TypeScript + Tailwind CSS, React Router. Clean, fashion-magazine look; mobile responsive.
- **Backend:** Python 3.11 + FastAPI, Pydantic, SQLite via SQLModel (easy to swap to Postgres later).
- **Image storage:** local `backend/media/` folder in dev (uploads, garments, models, results).
- **AI try-on:** a pluggable `TryOnProvider` interface in `backend/app/tryon/`:
  - `MockProvider` — returns the model photo with the garment pasted on; used for UI dev and tests, no GPU needed.
  - `HFSpaceProvider` — calls a free Hugging Face Space via `gradio_client`
    (candidates: FASHN VTON v1.5, IDM-VTON, CatVTON). Space name set in `.env`.
  - Provider chosen by `TRYON_PROVIDER` env var. Never hard-code one model.
- Try-on calls are slow (10–60 s): run them as background jobs, return a `job_id`, frontend polls `/api/tryon/{job_id}`.
- Cache results by hash of (person image, garment image) so the same combo is never generated twice.

## Folder layout
```
trythelook/
  frontend/          React app
  backend/
    app/
      main.py        FastAPI app + routers
      models.py      DB tables (Garment, ModelPhoto, Look, TryOnJob, User)
      routers/       garments.py, looks.py, tryon.py, uploads.py
      tryon/         base.py (interface), mock.py, hf_space.py
    media/           images (git-ignored except seed data)
    seed/            seed script + sample garment & model images
  docs/              report notes, diagrams, screenshots for reviews
```

## Rules for working in this repo
- Build in small, working steps; after each step, the app must still run.
- Explain what you changed in plain words — the team is learning and must present this in college reviews.
- Keep secrets (HF token etc.) in `.env`, never commit them; keep `.env.example` updated.
- Validate uploads: images only (jpg/png/webp), max 10 MB, resize large photos before try-on.
- User photos are personal: store them only for the try-on, allow deleting them, never make them public.
- Write simple tests for backend routes (pytest) and the try-on job flow using `MockProvider`.

## Build phases
1. Project setup: repo, frontend + backend skeletons, `/api/health`, README with run commands.
2. Garments + model photos: DB tables, seed script, lookbook page with filters.
3. Try-on job system with `MockProvider` (upload → job → poll → result page).
4. Mix & Match page on realistic model photos.
5. Real AI: `HFSpaceProvider`, caching, error handling and timeouts.
6. Saved looks + compare view.
7. Polish: loading states, responsive design, sample data that looks good in a demo.
8. Docs: architecture diagram, screenshots, results comparison of try-on models for the report.
