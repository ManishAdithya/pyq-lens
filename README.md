# PYQ Lens

Upload previous year question papers (PYQs) for a subject. PYQ Lens reads every question, groups the questions by topic, and shows:

- **Study these first**: topics ranked by how many papers ask them, the marks they carry, and how recently they were asked
- **Likely due**: topics that are usually asked but were missing from the latest paper
- **Rising and fading topics**: topics that show up more (or less) in recent papers
- **Repeated questions**: the same question asked almost word for word across years
- **Year-by-year heatmap**: marks per topic in every paper
- **Marks by unit** and **kinds of questions** (definition, theory, numerical, derivation and so on)

These are patterns from past papers, not predictions.

Live at **https://pyq-lens.onrender.com**. Sign up with an email and password; each account has its own private subjects and papers.

Everything is free and open source. There are no paid APIs and no API keys.

> **The shared website takes PDFs only: photos took 20–40 seconds each there. To upload photos, run PYQ Lens on your own computer, where they take about 5–10 seconds.**
>
> [![Run it on your computer](https://img.shields.io/badge/%F0%9F%92%BB_Run_it_on_your_computer-step--by--step_guide-7c5cff?style=for-the-badge)](#run-it-on-your-computer)
> [![Let an AI set it up for you](https://img.shields.io/badge/%F0%9F%A4%96_Too_lazy_to_set_up%3F-copy_a_prompt_for_your_AI-22d3ee?style=for-the-badge)](#let-an-ai-set-it-up-for-you)

![PYQ Lens demo](demo/pyq-lens-demo.gif)

The GIF plays at 2× speed. The full video is [demo/pyq-lens-demo.mp4](demo/pyq-lens-demo.mp4).

## What it reads

- **Digital PDFs**: the text layer is read directly, so these are almost instant.
- **Scanned PDFs and phone photos**: read with OCR. Sideways or upside-down photos are turned upright first, and diagrams are cropped out and kept with their questions.
- **Pasted text**: typed or copied questions.

### Uploading a pile of photos

Drop all the photos at once, even if they come from several papers. PYQ Lens reads them one by one with a progress bar, then:

- sorts them into papers using each page's header (exam name, year, month), the question numbering, and the print style
- skips photos that were already uploaded
- shows thumbnails of every paper so you can move a page, change the year, or fix the order before saving

Reading carries on in the background while you switch to other sections or subjects.

## How it works

```
PDF / photo / pasted text
   │  PyMuPDF reads the text layer; RapidOCR (Tesseract as fallback) reads photos and scans
   ▼
Page grouping          photos sorted into papers by header, numbering and style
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
| PDF and OCR | PyMuPDF, RapidOCR (PP-OCR on ONNX Runtime), Tesseract as a fallback |
| Analysis | scikit-learn (TF-IDF, cosine similarity, agglomerative clustering). sentence-transformers is optional |
| Database | SQLite locally, Postgres on [Neon](https://neon.com) when hosted |
| Sign-in | Neon Auth (email and password); the API checks each request's token |
| Frontend | React + TypeScript + Vite, plain CSS (dark theme) |
| Hosting | [Render](https://render.com) Free web service, optional OCR helper on [Modal](https://modal.com) |

## Run it on your computer

The shared website runs on free hosting, where each photo takes 20–40 seconds. On your own laptop it takes about 5–10 seconds (it uses up to 8 of your CPU cores), nothing falls asleep, and your papers stay on your computer. You don't need an account or any API keys.

There are two ways to set it up. **Docker** is the fewest steps. **Python + Node** needs no Docker and is easier to update and change.

### Let an AI set it up for you

Too lazy to set up? Copy the prompt below (click the copy icon at the top-right of the box) and paste it into ChatGPT, Claude, Gemini or any AI chat. It will walk you through the setup one step at a time and help if something goes wrong. If your AI can run commands on your computer (for example Claude Code, Cursor or GitHub Copilot in agent mode), it can do the whole setup for you.

```text
Help me run PYQ Lens on my own computer. It's a free, open-source web app
that reads previous-year exam papers. The code is at
https://github.com/ManishAdithya/pyq-lens and the setup guide is in the
"Run it on your computer" section of its README.

Please guide me step by step. I'm not very technical, so:
- First ask which operating system I use (Windows, macOS or Linux).
- Give me ONE step or command at a time, tell me where to type it, and wait
  for me to paste back what happened before moving on.
- Before installing anything, check whether I already have it
  (for example "git --version", "python --version", "node --version").

Use the "Python + Node" way from the README unless I already have Docker:
1. Install Git, Python 3.10-3.12 (on Windows tick "Add python.exe to PATH")
   and Node.js LTS, if missing.
2. git clone https://github.com/ManishAdithya/pyq-lens.git, then cd pyq-lens
3. python -m venv backend\.venv
4. backend\.venv\Scripts\pip install -r backend\requirements-dev.txt -r backend\requirements-ocr.txt
5. cd frontend; npm install; npm run build; cd ..
6. backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000
7. Open http://localhost:8000 (no sign-in needed on my own computer).
On macOS or Linux, use python3 and backend/.venv/bin/ instead of
backend\.venv\Scripts\.

If you can run commands on my computer yourself, do the steps for me and
tell me what you did. If a step fails, explain the error in plain words and
fix it. At the end, tell me the single command I need to start it again
next time, and how to stop it.
```

### What you need

| | Docker way | Python + Node way |
|---|---|---|
| Git | [git-scm.com](https://git-scm.com/downloads) | [git-scm.com](https://git-scm.com/downloads) |
| Docker Desktop | [docker.com](https://www.docker.com/products/docker-desktop/) | not needed |
| Python 3.10–3.12 | not needed | [python.org](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** while installing |
| Node.js 18 or newer | not needed | [nodejs.org](https://nodejs.org/) (the LTS version) |
| Disk space | about 2 GB | about 1 GB |

Any laptop from the last few years with 4 GB of RAM or more is enough.

### Step 1: Get the code from GitHub

1. Open https://github.com/ManishAdithya/pyq-lens.
2. Click the green **Code** button. You can either copy the HTTPS link (used below) or choose **Download ZIP** and unzip it if you don't want to install Git.
3. Open a terminal (PowerShell on Windows, Terminal on macOS) in the folder where you keep projects, and run:

```powershell
git clone https://github.com/ManishAdithya/pyq-lens.git
```
```powershell
cd pyq-lens
```

Every command below is run from this `pyq-lens` folder.

### Step 2, Docker way: build and start

Start Docker Desktop and wait until it says it is running. Then:

```powershell
docker compose up --build
```

The first build downloads Python, Node and the OCR models, so it takes 5–10 minutes. Later starts take a few seconds. When the log says `Uvicorn running`, go to step 3.

- To stop it, press `Ctrl+C`, or run `docker compose down`.
- To start it again later, run `docker compose up` (without `--build`).
- Your subjects and papers are kept in a Docker volume called `pyqlens-data`, so they survive restarts.

### Step 2, Python + Node way: install and start

**a. Create a Python environment and install the backend** (about 3 minutes):

```powershell
python -m venv backend\.venv
```
```powershell
backend\.venv\Scripts\pip install -r backend\requirements-dev.txt -r backend\requirements-ocr.txt
```

`requirements-ocr.txt` adds RapidOCR (about 100 MB) for reading phone photos and scanned papers. Without it, only digital PDFs and pasted text work.

**b. Build the website** (about 1 minute):

```powershell
cd frontend; npm install; npm run build; cd ..
```

**c. Start the server:**

```powershell
backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000
```

Leave this terminal open while you use the app, and press `Ctrl+C` to stop it. Next time, only step c is needed.

On macOS or Linux, use `python3` in step a, and `backend/.venv/bin/` instead of `backend\.venv\Scripts\`.

### Step 3: Open it

Go to http://localhost:8000. There is no sign-in on your own copy: click **New subject** and upload papers straight away.

- Your data is saved in `backend/data/pyqlens.db` (in the Docker volume for the Docker way). Copy that file to back it up.
- Other devices on the same Wi-Fi can use it too. Start the server with `--host 0.0.0.0` added, then open `http://<your laptop's IP>:8000` on the phone.

### Updating to the latest version

```powershell
git pull
```

Then either rebuild with `docker compose up --build`, or repeat steps a, b and c for the Python + Node way. Your saved papers are kept either way.

### If something goes wrong

| Problem | Fix |
|---|---|
| `python` or `npm` is not recognised | Close and reopen the terminal after installing. On Windows, reinstall Python with **Add python.exe to PATH** ticked. |
| `Address already in use` / port 8000 busy | Use another port, such as `--port 8001` (or change `8000:7860` to `8001:7860` in `docker-compose.yml`), and open http://localhost:8001. |
| Photos say OCR is not available | Install the OCR extra: `backend\.venv\Scripts\pip install -r backend\requirements-ocr.txt`, then restart the server. |
| The page is blank or out of date after `git pull` | Rebuild the website (step b) and restart the server. |
| It asks you to sign in | A `.env` or `.env.local` file sets `NEON_AUTH_*` or `DATABASE_URL`. Remove those lines to use the local, sign-in-free copy. |

Optional: Tesseract also works as a fallback OCR engine if it's installed (on Windows, `TESSERACT_CMD` in `.env` points to it). With a Postgres `DATABASE_URL`, Neon Auth is required (see [Settings](#settings)).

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

This creates six made-up Operating Systems papers (2019 to 2024) with patterns planted on purpose. Deadlocks are asked every year, virtualization is rising, file systems are fading, and disk scheduling is due. It then uploads them to the running local server.

## Host it online for free

The live site runs on two free services:

- **Render** (Free Docker web service) runs the website and API together, from the [Blueprint](https://render.com/docs/infrastructure-as-code) in `render.yaml`.
- **Neon** (Free Postgres plus Neon Auth) stores accounts, subjects, papers, and analysis, so nothing is lost when Render restarts.

Both are in **Singapore** (Render `singapore`, Neon `aws-ap-southeast-1`). Opening a subject runs several database queries, so keeping the server next to the database makes each one a ~2 ms hop instead of a ~170 ms round trip across an ocean. If you create your own Neon project in another region, change `region:` in `render.yaml` to the closest Render region.

### Steps

1. Push the repo, including `render.yaml`, to GitHub.
2. Create a free [Neon](https://neon.com) project. Click **Connect** and copy the pooled Postgres connection string, including its SSL settings.
3. Enable Neon Auth by running `neon deploy` from the repo root. This writes `NEON_AUTH_BASE_URL` and `NEON_AUTH_JWKS_URL` to `.env.local`. In Neon Auth's trusted domains, add the Render site origin, with `https://` and no trailing slash (for example `https://pyq-lens.onrender.com`).
4. In the [Render dashboard](https://dashboard.render.com/), choose **New → Blueprint** and connect the GitHub repo. Render reads the region from `render.yaml`, so there is nothing to pick. Fill in:
   - `DATABASE_URL`: the Neon connection string
   - `NEON_AUTH_BASE_URL` and `NEON_AUTH_JWKS_URL`: from `.env.local`
   - `OCR_SERVICE_URL`: leave empty unless you set up the [OCR helper](#faster-photo-reading-with-an-ocr-helper)
5. Once the service is live, open its `onrender.com` URL. Anyone with the link can create an account; each account sees only its own subjects. It accepts PDFs (and .txt or pasted text) only, because photos are too slow on Render Free. Before using it, everyone ticks a box saying they understand this, with a link to the guide for running it locally, where photos work. A copy on your own computer never shows this box.

Render can't move an existing service to another region. To change regions, disconnect the old Blueprint, delete the old service, and create a new Blueprint.

Pushing to `main` redeploys automatically. Render Free sleeps after 15 minutes without visitors, so the first visit after that takes about a minute.

### Photo reading on Render Free

The live site turns photos away (`PYQ_PDF_ONLY=1` in `render.yaml`). If you host your own copy and want photos anyway, set `PYQ_PDF_ONLY=0`; this section explains how they fit on Render Free.

Render Free has 512 MB of memory and about 0.1 CPU. The server uses RapidOCR, the same engine as local runs, so photos are turned upright, diagrams are kept, and spacing is read correctly. To fit in 512 MB, `render.yaml` sets three limits:

| Setting | Value | Why |
|---|---|---|
| `PYQ_OCR_DET_SIDE` | `1024` | Text detection on a large photo is what spikes memory. At 1024 px the peak is about 460 MB instead of about 640 MB, with the same questions found. |
| `PYQ_OCR_REC_BATCH` | `2` | Recognises fewer lines at once, which uses less memory. |
| `PYQ_OCR_PASSES` | `1` | Reads each photo once instead of twice. The second pass only helps with lines at a photo's edge and doubles the time on a slow CPU. |

The server also reads one photo at a time, so two uploads at once can't exceed the memory limit. On Render Free alone, expect about 20–40 seconds per photo. Digital PDFs need no OCR and are almost instant. Everything else (opening subjects, switching tabs) is fast.

### Faster photo reading with an OCR helper

Reading photos is limited by CPU. The same code can run as an **OCR helper** on a full CPU core, where a photo takes a few seconds. In OCR-only mode (`PYQ_OCR_ONLY=1`):

- only `/api/health` and `/api/ocr` exist
- there is no database, and photos are read and thrown away
- only requests with a valid PYQ Lens sign-in token are accepted

When the main app's `OCR_SERVICE_URL` is set, the browser sends photos to the helper. If the helper is asleep, down, or takes longer than 3 minutes, the photo is read on Render instead, so uploads keep working either way.

The helper is set up for [Modal](https://modal.com), whose free Starter plan includes $30 of compute a month. The helper uses one core only while reading and for 2 minutes after, so that covers thousands of photos. New Modal accounts are sometimes reviewed by hand before they can deploy. Once yours is active, run these from the repo root:

```powershell
backend\.venv\Scripts\pip install modal
```
```powershell
backend\.venv\Scripts\modal setup
```
```powershell
backend\.venv\Scripts\modal deploy ocr-helper/modal_app.py
```

Then on Render, set **pyq-lens → Environment → `OCR_SERVICE_URL`** to the `.modal.run` URL it prints. Details are in [`ocr-helper/README.md`](ocr-helper/README.md). A plain [`Dockerfile`](ocr-helper/Dockerfile) for other container hosts is in the same folder.

### How much it can hold

This Neon project has a 1 GiB storage limit on the Free plan. Photos themselves are not stored, only the text read from them and any cropped diagrams:

| Paper | Stored size |
|---|---|
| Text only | about 5 KB |
| With diagrams | about 35 KB |

So even 2,000 papers take roughly 30–70 MB, a small fraction of the limit. Neon Free also has a monthly compute allowance; the database sleeps when nobody is using the site, so normal student use stays well inside it.

## Writing a good syllabus

The Syllabus tab has the biggest effect on accuracy. Put one topic per line, with optional keywords after a colon:

```
Unit 3: Synchronization and Deadlocks
Process synchronization: critical section, semaphore, producer consumer, monitor
Deadlocks: banker's algorithm, safe state, deadlock avoidance, deadlock detection
```

Without a syllabus, topics are found automatically. That works, but the topic names are just keywords (for example "deadlock, banker algorithm").

## Settings

See [.env.example](.env.example). All settings are optional. The app reads shell variables first, then `.env`, then `.env.local`.

| Variable | Default | What it does |
|---|---|---|
| `DATABASE_URL` | SQLite in `backend/data/` | Postgres URL for hosting |
| `NEON_AUTH_BASE_URL`, `NEON_AUTH_JWKS_URL` | unset | Required with Postgres and for the OCR helper. Neon Auth sign-in and token checking |
| `OCR_SERVICE_URL` | unset | URL of the OCR helper. Photos are read there, with Render as the fallback |
| `PYQ_OCR_ONLY` | off | `1` runs the app as an OCR helper (no database, only `/api/health` and `/api/ocr`) |
| `PYQ_OCR_THREADS` | `1` on Render, otherwise your CPU cores (up to 8) | CPU threads for OCR; the Modal helper uses `2` |
| `PYQ_HOSTED_NOTICE` | on for Render, off elsewhere | Shows the PDFs-only note on sign-up; people must tick it before using the site |
| `PYQ_PDF_ONLY` | on for Render, off elsewhere | Accept PDFs and text only, and turn photos away (they take 20–40 s each on Render Free) |
| `PYQ_OCR_ALLOW_ANON` | off | `1` lets an OCR helper start without Neon Auth. For local testing only |
| `MAX_UPLOAD_MB` | 15 | Upload size limit per file |
| `MAX_PAGES` | 30 | Most files (pages) accepted for one paper |
| `TESSERACT_CMD` | auto | Path to `tesseract` if it isn't on PATH |
| `PYQ_OCR` | auto | Force an OCR engine: `rapidocr` or `tesseract` |
| `PYQ_OCR_DET_SIDE` | `0` (no cap) | Longest side for text detection; `1024` keeps peak memory near 460 MB |
| `PYQ_OCR_REC_BATCH` | RapidOCR default (6) | Lines recognised per batch; smaller uses less memory |
| `PYQ_OCR_PASSES` | `2` | `1` reads each photo once (faster on slow CPUs) |
| `PYQ_EMBEDDINGS` | `tfidf` | `sbert` for better matching (`pip install -r backend/requirements-ml.txt`, ~1 GB) |
| `CORS_ORIGINS` | none | Only if the frontend is served from another domain (the OCR helper sets this to the Render site) |

## Tests

```powershell
cd backend; .venv\Scripts\python -m pytest
```

The tests cover the question splitter, word-spacing fixes, page grouping, OCR extraction, the API end to end on the sample papers, and the OCR helper mode. They use a temporary SQLite database, never the hosted one.

## Limits to know about

- Splitting papers into questions is heuristic. Every paper can be opened and corrected in the Papers tab, and the analysis updates immediately.
- Numbering styles understood: `Q1.`, `1.`, `1)`, `(1)`, `1:`, `1/`, `1 Explain…`, parts `a)`/`(i)`. When printed numbers are unreadable (struck through, smudged), questions are found from the layout instead: a question ends at its `[N Marks]` tag and the next sentence starts the next one. Marks given once as `[2+1+2 Marks]` are shared out over the parts.
- Patterns from fewer than 4 to 5 papers are weak. The app warns you when that's the case.
- Handwritten papers OCR poorly. Printed or digital papers work best.
- The shared website takes PDFs only. Scanned PDFs still go through OCR there, so they are slow too; PDFs with a text layer are almost instant.
- Past papers are a guide, not a guarantee. Cover the whole syllabus.
- Run the server as a single process (plain `uvicorn app.main:app`, as the Docker images do). Analysis results are cached in memory, so with `--workers 2` or more, one worker would not see changes made through another.

## Project layout

```
backend/app/
  main.py        API routes, analysis cache, serves the built frontend
  auth.py        checks Neon Auth sign-in tokens
  extract.py     PDF / image / text → plain text (RapidOCR or Tesseract), upright detection
  figures.py     crops diagrams out of photos and pages
  pages.py       groups photos into papers (header, numbering, style), orders pages
  wordfix.py     puts back spaces OCR dropped ("deadlockavoidance")
  splitter.py    plain text → numbered questions with marks
  analysis.py    topic matching, trends, repeats, priority
  db.py          SQLAlchemy models (Subject → Paper → Question, Figure)
  config.py      environment settings
backend/tests/   unit and end-to-end tests
frontend/src/
  AuthGate.tsx   sign-in and sign-up screens
  batchStore.ts  photo batches that keep reading while you browse
  api.ts         API client (sends photos to the OCR helper when set)
  pages/, components/
ocr-helper/      OCR helper for Modal (modal_app.py) or any Docker host
render.yaml      Render Blueprint
samples/         sample paper generator and loader
```
