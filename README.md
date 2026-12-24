# TryTheLook

An interactive fashion lookbook with AI virtual try-on.
College mini project, GRIET (AI&ML dept).
Team: Karra Srinihal Reddy, P. Akhil, G. Rohith. Guide: Mr. Anil Kumar.

## Documentation
Report material is in [docs/](docs/): [report notes](docs/report-notes.md),
[architecture & diagrams](docs/architecture.md), [AI model comparison](docs/comparison/README.md),
[screenshots](docs/screenshots/) and [image credits](docs/image-credits.md).

## Project structure
```
trythelook/
  frontend/   React + Vite + TypeScript + Tailwind (the website)
  backend/    Python FastAPI (the API, database and AI try-on)
  local_ai/   optional: run the AI on your own NVIDIA graphics card
  docs/       report notes, diagrams, screenshots
```

## First-time setup

**Backend** (needs Python 3.11):
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux: cp .env.example .env
python -m seed.seed             # loads 8 sample models + 41 garments into the database
```

**Frontend** (needs Node 20+):
```bash
cd frontend
npm install
```

## Run the app (two terminals)

Terminal 1, the backend at http://localhost:8000:
```bash
cd backend
.venv\Scripts\activate
uvicorn app.main:app --reload
```

Terminal 2, the frontend at http://localhost:5173:
```bash
cd frontend
npm run dev
```

**Using the local AI** (`TRYON_PROVIDER=local`)? Start it first: double-click `local_ai/start.bat` and wait for
"Ready on NVIDIA…". One-time setup is in [local_ai/README.md](local_ai/README.md).

Open http://localhost:5173. The home page shows a green dot when it can reach the backend.
The API docs are at http://localhost:8000/docs.

## Demo day checklist
1. **The day before:** choose the engine you will demo with (`local` or `hf_space`) and run
   `python -m seed.pregenerate` in `backend/`. It generates the 11 featured looks in `seed/featured.json`
   with the real AI (about 20 min in total with `local`) and skips ones already done. If some fail
   (free online GPU quota), run it again later. With `local`, plug the laptop in and start `local_ai/start.bat` first.
2. Start the backend and frontend, open http://localhost:5173, and check the home page shows
   the row of 8 models under **Try the Look** and a green "Backend connected" dot. The row needs the
   cut-outs that `pregenerate` makes with the local AI; without them a simpler intro is shown.
3. Good demo path: **Home → drag to a look → click to zoom → Restyle this look (Mix & Match)** (instant, cached) → change only the bottom
   (only step 2 runs: ~40 s online, ~2 min local) → **♡ Save** → **Saved → Compare** → **Lookbook → filters → Try on** with a
   full-body photo → **Delete my photo**.
4. No internet at the venue? `local` works offline. No GPU either? Set `TRYON_PROVIDER=mock` and restart the backend: everything still
   works, with pasted-on "MOCK" results. (Featured looks only show for the engine that made them.)

## Tests
```bash
cd backend
.venv\Scripts\activate
pytest
```

## API so far
| Route | What it does |
|---|---|
| `GET /api/health` | server is up |
| `GET /api/garments?category=&colour=&occasion=&min_price=&max_price=` | lookbook items, all filters optional |
| `GET /api/garments/filters` | values for the filter bar |
| `GET /api/garments/{id}` | one garment |
| `GET /api/models?gender=` | realistic model photos for Mix & Match |
| `POST /api/uploads` | upload your photo (jpg/png/webp, max 10 MB; checked, rotated, resized, metadata removed) |
| `GET /api/uploads/{id}/image` | view your uploaded photo (private, only by its secret id) |
| `DELETE /api/uploads/{id}` | delete your photo **and every try-on result made from it** |
| `POST /api/tryon` | start a try-on: `{garment_id, upload_id}` or `{garment_id, model_id}` → returns a job id at once |
| `GET /api/tryon/{job_id}` | job status: `queued` → `running` → `done` / `failed` |
| `GET /api/tryon/{job_id}/result` | the finished image |
| `GET /api/looks` | this browser's saved looks, with pieces and total price (needs `X-Owner-Id` header) |
| `POST /api/looks` | save a finished result: `{job_id}` (saving twice keeps one) |
| `DELETE /api/looks/{id}` | remove a saved look |
| `POST /api/mix` | Mix & Match: `{model_id or upload_id, top_id?, bottom_id?}` or `{…, dress_id}` → the steps' job ids |

### How try-on works
AI try-on takes 10–60 seconds, too long for one web request. So the backend creates a **job**,
replies straight away with its id, and does the work in the background. The page asks for the job's
status every ~1 s and shows the image when it is `done`. Results are **cached** by a hash of
(person photo, garment photo, engine), so the same combination is never generated twice.

The engine is chosen by `TRYON_PROVIDER` in `.env`:
- `mock` pastes the garment over the photo and labels it "MOCK TRY-ON" (instant, no GPU).
- `hf_space` sends the photos to a try-on model running on a free Hugging Face GPU ("ZeroGPU") via
  `gradio_client`. One try-on takes about 30–60 s. Each Space has a small adapter in
  `backend/app/tryon/hf_space.py` that maps our inputs to its API. Errors (Space down, GPU quota used up,
  timeout) become a clear message on the result page instead of a crash.

- `local` sends the photos to `local_ai/server.py`, which runs the same FASHN model on this computer's own
  NVIDIA GPU. About 2 minutes per garment on an RTX 3050 laptop, but no daily limit, no internet, and the
  photos never leave the computer.

The engine's name is part of the cache key, so results from different AI models are never mixed up.
Example results are in [docs/screenshots/](docs/screenshots/).

### How Mix & Match works
An outfit is a **chain** of ordinary try-on jobs: step 1 puts the top on the model, step 2 puts the
bottom on step 1's result (a dress is a single step). Each step is cached on its own, so changing only
the bottom re-runs only step 2. The outfit is stored in the page address
(e.g. `/mix?model=5&top=13&bottom=28`); add `&show=1` to a link to show the look as soon as it opens.

### Saved looks without logins
There are no user accounts yet. Each browser makes a random secret id on its first visit
(stored in `localStorage`) and sends it as the `X-Owner-Id` header. Saved looks belong to that id, so
each browser only sees its own. The pieces of a look aren't copied: they are read from the job chain,
so there is one source of truth. Accounts could replace the id later without changing the pages.

**Privacy:** uploaded photos are not in any public folder, are served with `no-store` caching headers,
and can be deleted from the Try On page at any time.

Sample images and their licences: see [docs/image-credits.md](docs/image-credits.md).

## Configuration
Settings live in `backend/.env` (copied from `.env.example`, never committed):
- `TRYON_PROVIDER`: `mock` (instant fake result, for UI work and tests), `hf_space` (real AI on Hugging Face)
  or `local` (real AI on this computer's GPU, see [local_ai/README.md](local_ai/README.md))
- `HF_SPACE_NAME`: which AI model. Supported:
  - `fashn-ai/fashn-vton-1.5`: tops, bottoms and dresses (**recommended**, needed for Mix & Match)
  - `yisol/IDM-VTON`: tops only
- `HF_TOKEN`: your Hugging Face access token (huggingface.co → Settings → Access Tokens → "Read").
  Optional, but without it the free GPU quota is very small.
- `TRYON_TIMEOUT_SECONDS`: give up on an AI try-on after this long (default 180)
- `LOCAL_AI_URL`, `LOCAL_AI_TIMEOUT_SECONDS`: where the local AI runs, and its time limit (default 600)

Tip: use `mock` while working on pages, and `hf_space` for demos, to save free GPU time.

## Build progress
- [x] Phase 1: project setup, `/api/health`
- [x] Phase 2: garments and model photos, lookbook with filters
- [x] Phase 3: try-on job system (mock)
- [x] Phase 4: Mix & Match
- [x] Phase 5: real AI try-on via Hugging Face
- [x] Phase 6: saved looks and compare
- [x] Phase 7: polish
- [x] Phase 8: docs for the report
- [x] Extra: local AI on our own GPU (no daily limit)
