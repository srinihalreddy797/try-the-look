# TryTheLook

An interactive fashion lookbook with AI virtual try-on.
College mini project, GRIET (AI&ML dept).
Team: Karra Srinihal Reddy, P. Akhil, G. Rohith. Guide: Mr. Anil Kumar.

## Project structure
```
trythelook/
  frontend/   React + Vite + TypeScript + Tailwind (the website)
  backend/    Python FastAPI (the API, database and AI try-on)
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

Open http://localhost:5173. The home page shows a green dot when it can reach the backend.
The API docs are at http://localhost:8000/docs.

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
| `POST /api/mix` | Mix & Match: `{model_id or upload_id, top_id?, bottom_id?}` or `{…, dress_id}` → the steps' job ids |

### How try-on works
AI try-on takes 10–60 seconds, too long for one web request. So the backend creates a **job**,
replies straight away with its id, and does the work in the background. The page asks for the job's
status every ~1 s and shows the image when it is `done`. Results are **cached** by a hash of
(person photo, garment photo, engine), so the same combination is never generated twice.

The engine is chosen by `TRYON_PROVIDER` in `.env`. Right now only `mock` exists: it pastes the
garment over the photo and labels it "MOCK TRY-ON", so we can build and test everything without a GPU.
The real AI engine (`hf_space`) arrives in Phase 5.

### How Mix & Match works
An outfit is a **chain** of ordinary try-on jobs: step 1 puts the top on the model, step 2 puts the
bottom on step 1's result (a dress is a single step). Each step is cached on its own, so changing only
the bottom re-runs only step 2. The outfit is stored in the page address
(e.g. `/mix?model=5&top=13&bottom=28`); add `&show=1` to a link to show the look as soon as it opens.

**Privacy:** uploaded photos are not in any public folder, are served with `no-store` caching headers,
and can be deleted from the Try On page at any time.

Sample images and their licences: see [docs/image-credits.md](docs/image-credits.md).

## Configuration
Settings live in `backend/.env` (copied from `.env.example`, never committed):
- `TRYON_PROVIDER`: `mock` (no AI, for development) or `hf_space` (a real AI model on Hugging Face)
- `HF_SPACE_NAME`, `HF_TOKEN`: used only with `hf_space`

## Build progress
- [x] Phase 1: project setup, `/api/health`
- [x] Phase 2: garments and model photos, lookbook with filters
- [x] Phase 3: try-on job system (mock)
- [x] Phase 4: Mix & Match
- [ ] Phase 5: real AI try-on via Hugging Face
- [ ] Phase 6: saved looks and compare
- [ ] Phase 7: polish
- [ ] Phase 8: docs for the report
