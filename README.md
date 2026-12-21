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

Sample images and their licences: see [docs/image-credits.md](docs/image-credits.md).

## Configuration
Settings live in `backend/.env` (copied from `.env.example`, never committed):
- `TRYON_PROVIDER`: `mock` (no AI, for development) or `hf_space` (a real AI model on Hugging Face)
- `HF_SPACE_NAME`, `HF_TOKEN`: used only with `hf_space`

## Build progress
- [x] Phase 1: project setup, `/api/health`
- [x] Phase 2: garments and model photos, lookbook with filters
- [ ] Phase 3: try-on job system (mock)
- [ ] Phase 4: Mix & Match
- [ ] Phase 5: real AI try-on via Hugging Face
- [ ] Phase 6: saved looks and compare
- [ ] Phase 7: polish
- [ ] Phase 8: docs for the report
