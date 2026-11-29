# PYQ Lens

Upload previous year question papers (PYQs) for a subject. PYQ Lens reads every question, groups the questions by topic, and shows:

- **Study these first**: topics ranked by how many papers ask them, the marks they carry, and how recently they were asked
- **Likely due**: topics that are usually asked but were missing from the latest paper
- **Rising and fading topics**: topics that show up more (or less) in recent papers
- **Repeated questions**: the same question asked almost word for word across years
- **Year-by-year heatmap**: marks per topic in every paper
- **Marks by unit** and **kinds of questions** (definition, theory, numerical, derivation and so on)

These are patterns from past papers, not predictions.

PYQ Lens runs on your own computer. PDFs load in about a second, photos and scans take about 5–10 seconds each, and your papers never leave your computer. There is no account to create.

Everything is free and open source. There are no paid APIs and no API keys.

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
| Database | SQLite, one file on your computer |
| Frontend | React + TypeScript + Vite, plain CSS (dark theme), installable as an app |

## Run it on your computer

It takes about 10 minutes the first time. Photos and scans are read on your own CPU (up to 8 cores), so each one takes about 5–10 seconds, and nothing is uploaded anywhere.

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
7. Open http://localhost:8000 (no sign-in needed).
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

Go to http://localhost:8000 and click **New subject**. There is no sign-in: everything stays on this computer.

- **Install app** on the home page adds PYQ Lens to your Start menu, dock or home screen, so it opens in its own window. The server (step 2) still needs to be running.
- Your data is saved in `backend/data/pyqlens.db` (in the Docker volume for the Docker way). Copy that file to back it up.
- To use it from your phone on the same Wi-Fi, start the server with `--host 0.0.0.0` added (Docker way: change `127.0.0.1:8000:7860` to `8000:7860` in `docker-compose.yml`), then open `http://<your laptop's IP>:8000` on the phone. Anyone on that Wi-Fi can then open it too, so only do this on a network you trust.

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
| Photos are slow or the computer runs out of memory | See the OCR settings in [Settings](#settings): fewer threads, a capped detection size, or one reading pass. |

Optional: Tesseract also works as a fallback OCR engine if it's installed (on Windows, `TESSERACT_CMD` in `.env` points to it).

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

### Why there's no shared website

PYQ Lens used to run as a shared website on Render's free plan. That server had about a tenth of one CPU, so every photo or scanned page took 20–40 seconds to read, and a large scan could crash it. On your own computer the same page takes a few seconds, so PYQ Lens is now local-only.

### How much it can hold

Photos and PDFs themselves are not stored, only the text read from them and any cropped diagrams: about 5 KB per paper, or about 35 KB with diagrams. Even 2,000 papers take roughly 30–70 MB.

## Writing a good syllabus

The Syllabus tab has the biggest effect on accuracy. Put one topic per line, with optional keywords after a colon:

```
Unit 3: Synchronization and Deadlocks
Process synchronization: critical section, semaphore, producer consumer, monitor
Deadlocks: banker's algorithm, safe state, deadlock avoidance, deadlock detection
```

Without a syllabus, topics are found automatically. That works, but the topic names are just keywords (for example "deadlock, banker algorithm").

## Settings

See [.env.example](.env.example). All settings are optional. The app reads shell variables first, then `.env`.

| Variable | Default | What it does |
|---|---|---|
| `PYQ_DATA_DIR` | `backend/data` | Folder that holds the database (`pyqlens.db`) |
| `MAX_UPLOAD_MB` | 15 | Upload size limit per file |
| `MAX_PAGES` | 30 | Most files (pages) accepted for one paper |
| `TESSERACT_CMD` | auto | Path to `tesseract` if it isn't on PATH |
| `PYQ_OCR` | auto | Force an OCR engine: `rapidocr` or `tesseract` |
| `PYQ_OCR_THREADS` | your CPU cores (up to 8) | CPU threads for OCR |
| `PYQ_OCR_DET_SIDE` | `0` (no cap) | Longest side for text detection; `1024` keeps peak memory near 460 MB on low-memory computers |
| `PYQ_OCR_REC_BATCH` | RapidOCR default (6) | Lines recognised per batch; smaller uses less memory |
| `PYQ_OCR_PASSES` | `2` | `1` reads each photo once (faster on slow computers) |
| `PYQ_EMBEDDINGS` | `tfidf` | `sbert` for better matching (`pip install -r backend/requirements-ml.txt`, ~1 GB) |

## Tests

```powershell
cd backend; .venv\Scripts\python -m pytest
```

The tests cover the question splitter, word-spacing fixes, page grouping, OCR extraction (including photos saved as PDFs), settings, and the API end to end on the sample papers. They use a temporary database, never yours in `backend/data/`.

## Limits to know about

- Splitting papers into questions is heuristic. Every paper can be opened and corrected in the Papers tab, and the analysis updates immediately.
- Numbering styles understood: `Q1.`, `1.`, `1)`, `(1)`, `1:`, `1/`, `1 Explain…`, parts `a)`/`(i)`. When printed numbers are unreadable (struck through, smudged), questions are found from the layout instead: a question ends at its `[N Marks]` tag and the next sentence starts the next one. Marks given once as `[2+1+2 Marks]` are shared out over the parts.
- Patterns from fewer than 4 to 5 papers are weak. The app warns you when that's the case.
- Handwritten papers OCR poorly. Printed or digital papers work best.
- Past papers are a guide, not a guarantee. Cover the whole syllabus.
- Run the server as a single process (plain `uvicorn app.main:app`, as the Docker image does). Analysis results are cached in memory, so with `--workers 2` or more, one worker would not see changes made through another.

## Project layout

```
backend/app/
  main.py        API routes, analysis cache, serves the built frontend
  extract.py     PDF / image / text → plain text (RapidOCR or Tesseract), upright detection
  figures.py     crops diagrams out of photos and pages
  pages.py       groups photos into papers (header, numbering, style), orders pages
  wordfix.py     puts back spaces OCR dropped ("deadlockavoidance")
  splitter.py    plain text → numbered questions with marks
  analysis.py    topic matching, trends, repeats, priority
  db.py          SQLAlchemy models (Subject → Paper → Question, Figure), SQLite
  config.py      environment settings
backend/tests/   unit and end-to-end tests
frontend/src/
  batchStore.ts  photo batches that keep reading while you browse
  install.ts     "Install app" (works as a desktop or phone app)
  api.ts         API client
  pages/, components/
samples/         sample paper generator and loader
```
