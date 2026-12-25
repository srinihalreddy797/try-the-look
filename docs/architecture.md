# TryTheLook: architecture

This page explains how TryTheLook is built. The diagrams render on GitHub; PNG copies for the report
and slides are in [diagrams/](diagrams/).

## 1. System overview

TryTheLook has three parts: a **React website** (what users see), a **FastAPI backend** (rules, data
and background work), and an **AI try-on model** running either on a free Hugging Face GPU or on our own
laptop's GPU.

```mermaid
flowchart TB
    U([User's browser])

    subgraph FE["Frontend · React + Vite + TypeScript + Tailwind"]
        P0[Home<br/>Try the Look stage]
        P1[Lookbook]
        P2[Mix & Match]
        P3[Try On]
        P4[Saved & Compare]
    end

    subgraph BE["Backend · Python FastAPI"]
        R[API routes<br/>garments · models · uploads<br/>tryon · mix · looks · featured]
        J[Background<br/>try-on jobs]
        C{{Result cache<br/>SHA-256 key}}
        TP[TryOnProvider<br/>interface]
        M[MockProvider<br/>no AI, instant]
        H[HFSpaceProvider<br/>gradio_client]
        L[LocalProvider<br/>httpx]
        PG[Setup script<br/>seed.pregenerate<br/>makes the home page looks]
    end

    DB[(SQLite<br/>SQLModel)]
    FS[/media folder<br/>garments · models<br/>uploads · results<br/>cut-outs/]
    HF[[Hugging Face Space<br/>FASHN VTON v1.5 / IDM-VTON<br/>free ZeroGPU]]
    LA[[Local AI server · our own NVIDIA GPU<br/>FASHN VTON v1.5: try-on<br/>FASHN human parser: cut-outs]]

    U --> FE
    FE -- "JSON over HTTP (/api)" --> R
    R --> DB
    R --> FS
    R --> C
    R -- "start job" --> J
    J --> TP
    TP --> M
    TP --> H
    TP --> L
    L <-- "images in, result back<br/>(stay on this computer)" --> LA
    H -- "person + garment images" --> HF
    HF -- "result image" --> H
    J --> FS
    J --> DB
    J ~~~ PG
    PG <-- "finished look in,<br/>cut-out back" --> LA
    PG -- "save cut-out" --> FS
```

**Why this design**
- **Background jobs + polling.** AI try-on takes 30–60 s online and about 2 min on our laptop, longer than a web request should wait.
  The backend replies at once with a job id; the page asks for its status every ~1 s.
- **Pluggable AI engine.** Every engine implements one method, `run(person, garment, category) → image`.
  Swapping AI models (or using the instant mock while developing) changes one setting in `.env`.
- **Cache.** The same inputs always produce the same result, so results are stored under a fingerprint
  of the inputs and never generated twice. This saves free GPU time and makes demos instant.
- **Cut-outs made in advance.** The home page stage shows models without a background. The setup script
  sends each finished look to the local AI server, where a human parser marks which pixels belong to the
  person and makes the rest transparent. This is done only for our own model photos, never for user photos.

## 2. One try-on request, step by step

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Web as Website (React)
    participant API as FastAPI
    participant DB as SQLite
    participant Job as Background job
    participant AI as AI model<br/>(Hugging Face or our own GPU)

    User->>Web: Upload a full-body photo
    Web->>API: POST /api/uploads (image file)
    API->>API: Check type & size, fix rotation,<br/>resize, remove EXIF/GPS
    API->>DB: Save Upload (random secret id)
    API-->>Web: { id }

    User->>Web: Choose a garment, press "Try it on"
    Web->>API: POST /api/tryon { upload_id, garment_id }
    API->>DB: Same inputs done before? (cache key)
    alt Cached
        API-->>Web: existing job (status: done)
    else New
        API->>DB: Create TryOnJob (status: queued)
        API-->>Web: { job_id } — replies immediately
        API->>Job: start in background
        Job->>DB: status = running
        Job->>AI: person photo + garment photo + category
        AI-->>Job: result image<br/>(≈30–60 s online, ≈2 min on our GPU)
        Job->>DB: status = done, result path
    end

    loop every 1.2 s until done or failed
        Web->>API: GET /api/tryon/{job_id}
        API-->>Web: { status }
    end
    Web->>API: GET /api/tryon/{job_id}/result
    API-->>Web: image (private, no-store)
```

## 3. Mix & Match: outfits as a chain of steps

An outfit is built one garment at a time. Each step is an ordinary try-on job whose input photo is
the previous step's result (`base_job_id`).

```mermaid
flowchart LR
    A[Model photo<br/>Mei] -- "step 1: + top<br/>Sunshine Crop Cami" --> B[Result A]
    B -- "step 2: + bottom<br/>Cream Straight Chinos" --> C[Final look]

    A -. "cache key 1 = hash(model photo, cami, engine)" .- B
    B -. "cache key 2 = hash(key 1, chinos, engine)" .- C
```

Because step 2's key is built from step 1's key, **changing only the bottom re-runs only step 2**;
step 1 comes from the cache. A dress replaces the chain with a single step.

## 4. Life of a job

```mermaid
stateDiagram-v2
    [*] --> queued: POST /api/tryon or /api/mix
    queued --> running: background job starts
    running --> done: image saved
    running --> failed: AI error · quota used up · timeout (180 s online, 600 s local)
    queued --> failed: stuck far past the time limit<br/>(e.g. server stopped)
    running --> failed: stuck far past the time limit
    done --> [*]
    failed --> [*]: never reused by the cache,<br/>so asking again retries
```

## 5. Database

```mermaid
erDiagram
    GARMENT {
        int id PK
        string slug
        string name
        string category "top | bottom | dress"
        string colour
        string occasion "casual | work | party"
        int price "rupees"
        string image_path
    }
    MODELPHOTO {
        int id PK
        string slug
        string name
        string gender
        string image_path
    }
    UPLOAD {
        string id PK "random, unguessable"
        string image_path
        string image_hash
    }
    TRYONJOB {
        string id PK
        string status "queued | running | done | failed"
        string provider "e.g. hf_space:fashn-ai/fashn-vton-1.5"
        string cache_key
        string result_path
        string error
    }
    LOOK {
        string id PK
        string owner "random per-browser id"
    }

    GARMENT ||--o{ TRYONJOB : "is worn in"
    MODELPHOTO |o--o{ TRYONJOB : "person (our model)"
    UPLOAD |o--o{ TRYONJOB : "person (user photo)"
    TRYONJOB |o--o{ TRYONJOB : "base_job_id (previous step)"
    TRYONJOB ||--o{ LOOK : "saved as"
```

## 6. Privacy of user photos

| Rule | How it is done |
|---|---|
| Only real images, max 10 MB | Content check with Pillow (not just the file name), size limit, in browser *and* server |
| No hidden personal data | Photos are re-encoded, which removes EXIF data such as GPS location |
| Never public | Uploads are not in any public folder; served only via `/api/uploads/{secret id}` with `Cache-Control: no-store` |
| Can stay on the computer | With `TRYON_PROVIDER=local` the AI runs on our own GPU, so photos are never sent over the internet |
| Can be deleted | "Delete my photo" removes the photo, every try-on result made from it, and saved looks built on them |
| Users are told | When the online AI is on, the Try On page says the photo is sent to an AI service on Hugging Face |
| Saved looks are per browser | A random id in the browser (`X-Owner-Id`) owns the looks; other browsers can't list or delete them |

## 7. Project structure

```
trythelook/
  frontend/src/
    pages/        Home, Lookbook, MixMatch, TryOn, TryOnResult, Saved, NotFound
    components/   Layout, GarmentCard, GarmentPicker, GarmentStrip, PhotoUpload, SaveLookButton
    lib/api.ts    every call to the backend, in one place
  backend/
    app/main.py           FastAPI app, routers, static files
    app/models.py         database tables
    app/routers/          garments, model_photos, uploads, tryon, mix, looks, featured
    app/tryon/            base.py (interface), mock.py, local.py, hf_space.py (+ adapters per Space)
    app/images.py         upload checks, resizing, EXIF removal
    seed/                 catalogue, sample images, featured looks, pregenerate script
    tools/compare_models  AI model comparison for the report
    tests/                61 pytest tests
  local_ai/server.py      runs FASHN VTON v1.5 on our own GPU (separate program)
  docs/                   this page, diagrams, screenshots, comparison, report notes
```
