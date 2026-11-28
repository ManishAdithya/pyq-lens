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

The app is one Docker image: the API also serves the built website. Free hosts wipe their disk when they restart, so keep the data in a free Postgres database.

1. **Database:** create a free project on [Neon](https://neon.tech) or [Supabase](https://supabase.com) and copy its connection string.
2. **App:** deploy the Dockerfile to either of these:
   - **[Hugging Face Spaces](https://huggingface.co/spaces)** (free CPU with 16 GB RAM): create a Space with the *Docker* SDK and push this repo. The image listens on port 7860, which is the Spaces default. Add `app_port: 7860` and `sdk: docker` to the Space's README front matter.
   - **[Render](https://render.com)** or **[Koyeb](https://www.koyeb.com)**: create a new web service from your GitHub repo and choose Docker. They set `PORT` automatically.
3. **Settings** (as environment variables or secrets on the host):
   - `DATABASE_URL`: the Postgres connection string
   - `UPLOAD_KEY`: a password. Anyone can view the analysis, but adding or editing papers needs this key, so a link shared with 50 classmates can't be vandalised.

Free tiers sleep when idle, so the first visit after a while can take 30 to 60 seconds.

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
| `UPLOAD_KEY` | none (open) | Key required to add, edit or delete |
| `MAX_UPLOAD_MB` | 15 | Upload size limit |
| `TESSERACT_CMD` | auto | Path to `tesseract` if it isn't on PATH |
| `PYQ_OCR` | auto | Force an OCR engine: `rapidocr` or `tesseract` |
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
