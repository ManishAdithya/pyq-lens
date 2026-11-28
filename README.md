# PYQ Lens

Upload previous year question papers (PYQs) for a subject. PYQ Lens reads every question, groups the questions by topic, and shows:

- **Study these first**: topics ranked by how many papers ask them, the marks they carry, and how recently they were asked
- **Likely due**: topics that are usually asked but were missing from the latest paper
- **Rising and fading topics**: topics that show up more (or less) in recent papers
- **Repeated questions**: the same question asked almost word for word across years
- **Year-by-year heatmap**: marks per topic in every paper
- **Marks by unit** and **kinds of questions** (definition, theory, numerical, derivation and so on)

Everything is free and open source. There are no paid APIs and no API keys.

## How it works

```
PDF / photo / pasted text
   │  PyMuPDF reads the text layer; Tesseract OCR handles scanned pages
   ▼
Question splitter      Q1 / 1. / 1(a) / (i) / PART A / [10] / (5 Marks) / CO2 L3 …
   ▼
Topic matching         Syllabus given → each question is matched to the closest topic
                       No syllabus    → questions are clustered by shared wording
   ▼
Pattern analysis       frequency, marks share, trend, due, repeats, question types
   ▼
React dashboard
```

| Part | Tech |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy |
| PDF and OCR | PyMuPDF, RapidOCR (ONNX), Tesseract as a fallback |
| Analysis | scikit-learn (TF-IDF, cosine similarity, agglomerative clustering). sentence-transformers is optional |
| Database | SQLite locally, any Postgres (Neon or Supabase) when hosted |
| Frontend | React + TypeScript + Vite, plain CSS, light and dark mode |

## Run it on your computer

### Option A: Docker (easiest, includes OCR)

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/), then:

```powershell
git clone <your-repo-url> pyq-lens
```
```powershell
cd pyq-lens; docker compose up --build
```

Open http://localhost:8000.

### Option B: Without Docker

You need Python 3.10+ and Node.js 18+.

```powershell
cd backend; python -m venv .venv; .venv\Scripts\pip install -r requirements-dev.txt
```
```powershell
cd frontend; npm install; npm run build
```
```powershell
backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000
```

Open http://localhost:8000. (On macOS or Linux, use `.venv/bin/` instead of `.venv\Scripts\`.)

For **phone photos and scanned papers**, also install the OCR extra (about 100 MB, no system program needed):

```powershell
backend\.venv\Scripts\pip install -r backend\requirements-ocr.txt
```

This installs RapidOCR, which copes well with tilted, unevenly lit phone photos. Tesseract also works as a fallback if it's installed (on Windows, `TESSERACT_CMD` in `.env` points to it). Digital PDFs and pasted text work without either.

When a paper was photographed page by page, select all the photos together. PYQ Lens offers **"These are pages of one paper"**, so they upload as a single paper in page order.

### Frontend development (hot reload)

Run the API as above, then in a second terminal:

```powershell
cd frontend; npm run dev
```

Open http://localhost:5173. Calls to `/api` are proxied to port 8000.

### Try it with sample data

```powershell
backend\.venv\Scripts\python samples\make_samples.py
```
```powershell
backend\.venv\Scripts\python samples\load_samples.py
```

This creates six made-up Operating Systems papers (2019 to 2024) with patterns planted on purpose. Deadlocks are asked every year, virtualization is rising, file systems are fading, and disk scheduling is due. It then uploads them to the running server.

## Host it online for free

The [Render Blueprint](https://render.com/docs/infrastructure-as-code) in `render.yaml` deploys the website and API together on a Free Docker web service. A free Neon Postgres database keeps subjects, papers, and analysis data across Render restarts.

For local development against a linked Neon branch, run `neon deploy` from the repo root to sync its connection settings. FastAPI uses the pooled `DATABASE_URL` through SQLAlchemy and psycopg. It reads shell variables first, then `.env`, then `.env.local`. Docker Compose also loads both files, with `.env` taking precedence. Without a database URL, the app uses local SQLite.

1. Push the repo, including `render.yaml`, to GitHub.
2. Create a free [Neon](https://neon.com) project. Click **Connect** and copy the Postgres connection string, including its SSL settings.
3. Enable managed Neon Auth with `neon deploy`. Add the Render site origin to the Neon Auth trusted domains. Use the origin with `https://` and without a trailing slash.
4. In the [Render dashboard](https://dashboard.render.com/), choose **New → Blueprint** and connect the GitHub repo. For an existing service, set these values in its **Environment** settings:
   - `DATABASE_URL` is the Neon connection string.
   - `NEON_AUTH_BASE_URL` and `NEON_AUTH_JWKS_URL` come from `.env.local` after `neon deploy`.
5. Once the service is live, open its `onrender.com` URL. Anyone with the link can create an account and access their own subjects, papers, and analysis. The first visit after the service sleeps can take about a minute.

The Free deployment uses RapidOCR, the same engine as local runs, so photos are turned upright, diagrams are kept, and spacing is read correctly. Render Free has 512 MB of memory and 0.1 CPU, so `render.yaml` sets three limits:

| Setting | Value | Why |
|---|---|---|
| `PYQ_OCR_DET_SIDE` | `1024` | Text detection on a large photo is what spikes memory. At 1024 px the peak is about 460 MB instead of about 640 MB, with the same questions found. |
| `PYQ_OCR_REC_BATCH` | `2` | Recognises fewer lines at once, which uses less memory. |
| `PYQ_OCR_PASSES` | `1` | Reads each photo once instead of twice. The second pass only helps with lines at a photo's edge and doubles the time on a slow CPU. |

The server also reads one photo at a time, so two uploads at once can't exceed the memory limit. Expect roughly 30–60 seconds per photo on Render Free. Digital PDFs need no OCR and are almost instant. For faster OCR, any host with 1 GB+ of RAM and a full CPU can drop these limits.

### Faster photo reading with a free OCR helper

A free [Hugging Face Space](https://huggingface.co/spaces) has 2 vCPUs and 16 GB of RAM, so it reads photos many times faster than Render Free. It can serve as an OCR helper: the same code runs in OCR-only mode (`PYQ_OCR_ONLY=1`), where only `/api/health` and `/api/ocr` exist. It has no database, stores nothing, and accepts only requests with a valid Neon sign-in token. The browser sends photos to it and falls back to Render if the helper is asleep or down.

1. On Hugging Face, choose **New Space**. Pick the **Docker** SDK with a **Blank** template, **CPU basic (free)** hardware, and **Public** visibility so the browser can reach it. A name like `pyq-lens-ocr` works well.
2. Upload the two files from [`hf-space/`](hf-space/) to the Space: `Dockerfile` and `README.md`. The Dockerfile builds from this GitHub repo.
3. In the Space, open **Settings → Variables and secrets** and add these variables:
   - `NEON_AUTH_BASE_URL` and `NEON_AUTH_JWKS_URL`: the same values as on Render
   - `CORS_ORIGINS`: `https://pyq-lens.onrender.com`
   - `PYQ_OCR_THREADS`: `2`
4. Once the Space shows **Running**, set `OCR_SERVICE_URL` on Render to the Space's URL, for example `https://<username>-pyq-lens-ocr.hf.space`. Render redeploys.

Free Spaces sleep after about 48 hours without use. The app wakes the helper as soon as photos are added; until it is awake, photos are read on Render.

## Writing a good syllabus

The Syllabus tab has the biggest effect on accuracy. Put one topic per line, with optional keywords after a colon:

```
Unit 3: Synchronization and Deadlocks
Process synchronization: critical section, semaphore, producer consumer, monitor
Deadlocks: banker's algorithm, safe state, deadlock avoidance, deadlock detection
```

Without a syllabus, topics are found automatically. That works, but the topic names are just keywords (for example "deadlock, banker algorithm").

## Settings

See [.env.example](.env.example). All settings are optional.

| Variable | Default | What it does |
|---|---|---|
| `DATABASE_URL` | SQLite in `backend/data/` | Postgres URL for hosting |
| `NEON_AUTH_BASE_URL`, `NEON_AUTH_JWKS_URL` | unset | Required with Postgres. Managed Neon Auth sign-in and token verification |
| `MAX_UPLOAD_MB` | 15 | Upload size limit |
| `TESSERACT_CMD` | auto | Path to `tesseract` if it isn't on PATH |
| `PYQ_OCR` | auto | Force an OCR engine: `rapidocr` or `tesseract` |
| `PYQ_OCR_DET_SIDE` | `0` (no cap) | Longest side for text detection; `1024` keeps peak memory near 460 MB |
| `PYQ_OCR_REC_BATCH` | RapidOCR default (6) | Lines recognised per batch; smaller uses less memory |
| `PYQ_OCR_PASSES` | `2` | `1` reads each photo once (faster on slow CPUs) |
| `MAX_PAGES` | 30 | Most files (pages) accepted for one paper |
| `PYQ_EMBEDDINGS` | `tfidf` | `sbert` for better matching (`pip install -r backend/requirements-ml.txt`, ~1 GB) |
| `CORS_ORIGINS` | none | Only if the frontend is hosted on another domain |

## Tests

```powershell
cd backend; .venv\Scripts\python -m pytest
```

## Limits to know about

- Splitting papers into questions is heuristic. Every paper can be opened and corrected in the Papers tab, and the analysis updates immediately.
- Numbering styles understood: `Q1.`, `1.`, `1)`, `(1)`, `1:`, `1/`, `1 Explain…`, parts `a)`/`(i)`. When printed numbers are unreadable (struck through, smudged), questions are found from the layout instead: a question ends at its `[N Marks]` tag and the next sentence starts the next one. Marks given once as `[2+1+2 Marks]` are shared out over the parts.
- Patterns from fewer than 4 to 5 papers are weak. The app warns you when that's the case.
- Handwritten papers OCR poorly. Printed or digital papers work best.
- Past papers are a guide, not a guarantee. Cover the whole syllabus.

## Project layout

```
backend/app/
  main.py        API routes, serves the built frontend
  extract.py     PDF / image / text → plain text (RapidOCR or Tesseract)
  wordfix.py     puts back spaces OCR dropped ("deadlockavoidance")
  splitter.py    plain text → numbered questions with marks
  analysis.py    topic matching, trends, repeats, priority
  db.py          SQLAlchemy models (Subject → Paper → Question)
  config.py      environment settings
backend/tests/   splitter unit tests + end-to-end API tests on the sample papers
frontend/src/    React app (pages/, components/)
samples/         sample paper generator and loader
```
