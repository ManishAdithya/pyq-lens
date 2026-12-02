# PYQ Lens

**Find out what your exam keeps asking.** Give PYQ Lens a few years of previous year question papers (PYQs) for a subject, as PDFs or phone photos. It reads every question, groups them by topic, and shows which topics come up most, which are rising, which questions repeat, and what might be due this year.

🌐 **Website: [pyq-lens.vercel.app](https://pyq-lens.vercel.app)**, a quick tour of what it does and how to set it up.

![PYQ Lens demo: creating a subject, uploading PDFs and phone photos, adding the syllabus, and reading the results](demo/pyq-lens-demo.gif)

<sub>The GIF plays at 2× speed. Watch the full video (1080p, 1:52): [demo/pyq-lens-demo.mp4](demo/pyq-lens-demo.mp4)</sub>

> [!IMPORTANT]
> **PYQ Lens runs on your own computer. There is nothing to sign up for.** (The website above only explains it; the app itself isn't hosted online.)
> You download it once (about 10 minutes), start it, and open it in your browser at `http://localhost:8000`.
> Your papers never leave your computer, there is no account and no API key, and it is free and open source.

[![Set it up on your computer](https://img.shields.io/badge/%F0%9F%92%BB_Set_it_up-step--by--step_guide-b8f03a?style=for-the-badge&labelColor=17171b)](#set-it-up-on-your-computer)
[![Let an AI set it up for you](https://img.shields.io/badge/%F0%9F%A4%96_Too_lazy_to_set_up%3F-copy_a_prompt_for_your_AI-4ade80?style=for-the-badge&labelColor=17171b)](#let-an-ai-set-it-up-for-you)
[![Website](https://img.shields.io/badge/%F0%9F%8C%90_Website-pyq--lens.vercel.app-f4f4f5?style=for-the-badge&labelColor=17171b)](https://pyq-lens.vercel.app)

## Contents

- [What it does](#what-it-does)
- [Set it up on your computer](#set-it-up-on-your-computer)
  - [Quick start](#quick-start)
  - [Let an AI set it up for you](#let-an-ai-set-it-up-for-you)
  - [Step-by-step: Windows](#step-by-step-windows)
  - [Step-by-step: macOS and Linux](#step-by-step-macos-and-linux)
  - [Or use Docker](#or-use-docker)
- [Use it on your phone](#use-it-on-your-phone)
- [Using it](#using-it)
- [Everyday use: start, stop, update, back up](#everyday-use-start-stop-update-back-up)
- [If something goes wrong](#if-something-goes-wrong)
- [Writing a good syllabus](#writing-a-good-syllabus)
- [Limits to know about](#limits-to-know-about)
- [For developers](#for-developers)

---

## What it does

### It reads your papers

| You give it | What happens | Time per page |
|---|---|---|
| **Digital PDFs** (text you can select) | The text is read directly | about 1 second |
| **Scanned PDFs and phone photos** | Read with OCR on your computer. Sideways or upside-down photos are turned upright, and diagrams are cut out and kept with their questions | about 5–10 seconds |
| **Pasted text** | Typed or copied questions | instant |

Each paper is split into numbered questions with their marks: `Q1`, `1.`, `1(a)`, `(i)`, `PART A`, `[10]`, `(5 Marks)` and similar styles are all understood.

**A pile of photos at once.** Drop in every photo you have, even from several different papers. PYQ Lens reads them one by one with a progress bar, then sorts them into papers using each page's exam header (name, month, year), the question numbering and the print style. Photos you already uploaded are skipped. You see thumbnails of every paper, can move a page, fix the year or the order, and then save. Reading carries on in the background while you look at other tabs.

**One PDF with several exams.** A PDF can hold one exam or a whole collection (say, five years of end-sems in one file). PYQ Lens reads it page by page and splits it into one paper per exam: a page with an exam header starts a new paper, and so does a page where the numbering starts again at question 1. If the pages are in order, each paper keeps them in that order; if they're jumbled (scanner apps often save a pile of photos in any order), they're matched up like photos. Either way you get the same review screen, with a thumbnail of every page, before anything is saved.

### It shows you the patterns

Every subject has five tabs:

| Tab | What you see |
|---|---|
| **Overview** | **Study these first**: topics ranked by how many papers ask them, the marks they carry and how recently they were asked. **Rising and due**: topics asked more in recent papers, and topics usually asked but missing from the latest paper. **Might come up in future**: syllabus topics never asked yet. **Kinds of questions** (definition, theory, numerical, derivation, diagram…) and **Marks by unit**. |
| **Topics** | Every topic with its papers, questions, marks and priority, and the questions behind it. Switch to **Year by year** for a heatmap of marks per topic in every paper. |
| **Repeated questions** | Questions asked almost word for word in different years. These are the easiest marks to prepare for. |
| **Papers** | Upload papers, and open any paper to check how it was split. Edit, delete or add a question if the reader got something wrong; the analysis updates at once. |
| **Syllabus** | Paste your syllabus so topics get their real names (see [Writing a good syllabus](#writing-a-good-syllabus)). Without one, topics are found automatically from shared wording. There is also a ready-made prompt to let an AI write it for you. |

**Install it like an app.** The **Install app** button on the home page adds PYQ Lens to your Start menu, dock or home screen, so it opens in its own window. (PYQ Lens itself still has to be running; see [Everyday use](#everyday-use-start-stop-update-back-up).)

> These are patterns from past papers, not predictions. Use them to prioritise revision **after** covering the whole syllabus.

---

## Set it up on your computer

> [!TIP]
> ⭐ **Found PYQ Lens helpful? [Star the repository](https://github.com/ManishAdithya/pyq-lens)**, using the **Star** button at the top-right of this page. It takes one click and helps other students find it.

You set it up once. After that, starting it takes one command.

**What you need**

| | |
|---|---|
| Computer | Windows 10/11, macOS or Linux, with 4 GB of RAM or more and about 1 GB of free space |
| [Git](https://git-scm.com/downloads) | To download the code. (Or use **Code → Download ZIP** on GitHub instead.) |
| [Python 3.11 or 3.12](https://www.python.org/downloads/) | Runs the part that reads papers. **On Windows, tick "Add python.exe to PATH" in the installer.** |
| [Node.js 22 LTS or newer](https://nodejs.org/) | Builds the screens you see. Only needed during setup and updates. |

Not sure if you have them? Open a terminal and run `git --version`, `python --version` (on macOS: `python3 --version`) and `node --version`. Each should print a version number.

### Quick start

Already have Git, Python and Node? Run these in PowerShell (Windows), one at a time:

```powershell
git clone https://github.com/ManishAdithya/pyq-lens.git
```
```powershell
cd pyq-lens
```
```powershell
python -m venv backend\.venv
```
```powershell
backend\.venv\Scripts\pip install -r backend\requirements-ocr.txt
```
```powershell
cd frontend; npm install; npm run build; cd ..
```
```powershell
backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000
```

Then open **http://localhost:8000**. On macOS or Linux, see [the macOS and Linux steps](#step-by-step-macos-and-linux).

### Let an AI set it up for you

Too lazy to set up? Copy the prompt below (click the copy icon at the top-right of the box) and paste it into ChatGPT, Claude, Gemini or any AI chat. It will walk you through the setup one step at a time, help if something goes wrong, and then offer to set it up on your phone too. If your AI can run commands on your computer (for example Claude Code, Cursor or GitHub Copilot in agent mode), it can do the whole setup for you.

```text
Help me run PYQ Lens on my own computer. It's a free, open-source app that
reads previous-year exam papers and runs locally (it isn't hosted online).
The code is at https://github.com/ManishAdithya/pyq-lens and the setup
guide is in the "Set it up on your computer" and "Use it on your phone"
sections of its README.

Please guide me step by step. I'm not very technical, so:
- First ask which operating system I use (Windows, macOS or Linux).
- Give me ONE step or command at a time, tell me where to type it, and wait
  for me to paste back what happened before moving on.
- Before installing anything, check whether I already have it
  (for example "git --version", "python --version", "node --version").

Steps (Windows, in PowerShell):
1. Install Git, Python 3.11 or 3.12 (tick "Add python.exe to PATH") and
   Node.js 22 LTS, if missing.
2. git clone https://github.com/ManishAdithya/pyq-lens.git, then cd pyq-lens
3. python -m venv backend\.venv
4. backend\.venv\Scripts\pip install -r backend\requirements-ocr.txt
5. cd frontend; npm install; npm run build; cd ..
6. backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000
7. Open http://localhost:8000 (no sign-in needed).
On macOS or Linux, use python3 in step 3 and backend/.venv/bin/ instead of
backend\.venv\Scripts\ in steps 4 and 6.

If you can run commands on my computer yourself, do the steps for me and
tell me what you did. If a step fails, explain the error in plain words and
fix it. At the end, tell me the single command I need to start it again
next time, and how to stop it.

Then ask whether I also want to use PYQ Lens on my phone. If yes:
- Ask if my phone and laptop are on the same home Wi-Fi. If I'm on college
  or office Wi-Fi (which often blocks this), have me turn on my phone's
  hotspot and connect the laptop to it instead.
- Restart it with --host 0.0.0.0 added to the command in step 6.
- Help me find the laptop's address (Windows: ipconfig, the IPv4 Address
  of the Wi-Fi adapter; macOS: ipconfig getifaddr en0; Linux: hostname -I).
- Have me open http://<that address>:8000 in the phone's browser.
- If it doesn't load, help me set the network to Private in Windows
  settings and allow Python through the firewall.
- Remind me that anyone on the same network can then open it, so I should
  only do this on networks I trust.
```

### Step-by-step: Windows

**1. Install the three tools** (skip any you already have)

- **Git**: [git-scm.com/downloads](https://git-scm.com/downloads). Click Next through the installer; the defaults are fine.
- **Python 3.11 or 3.12**: [python.org/downloads](https://www.python.org/downloads/). On the first installer screen, **tick "Add python.exe to PATH"**, then click Install Now.
- **Node.js**: [nodejs.org](https://nodejs.org/). Download the **LTS** version and click Next through the installer.

Close any open terminal windows afterwards, so the new tools are found.

**2. Open PowerShell in the folder where you keep projects**

Open File Explorer, go to a folder such as `Documents`, click the address bar, type `powershell` and press Enter. A PowerShell window opens in that folder.

**3. Download PYQ Lens**

```powershell
git clone https://github.com/ManishAdithya/pyq-lens.git
```
```powershell
cd pyq-lens
```

This creates a `pyq-lens` folder. Every command below is run from inside it.

**4. Install the part that reads papers** (about 3 minutes)

```powershell
python -m venv backend\.venv
```
```powershell
backend\.venv\Scripts\pip install -r backend\requirements-ocr.txt
```

The first command makes a private Python folder for PYQ Lens (`backend\.venv`), so nothing else on your computer is changed. The second downloads and installs everything into it, including the reader for photos and scans (about 600 MB).

**5. Build the screens** (about 1 minute)

```powershell
cd frontend; npm install; npm run build; cd ..
```

**6. Start PYQ Lens**

```powershell
backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000
```

When you see `Uvicorn running on http://127.0.0.1:8000`, it's ready. **Leave this window open** while you use PYQ Lens.

**7. Open it**

Go to **http://localhost:8000** in Chrome, Edge or any browser. You're done; see [Using it](#using-it).

### Step-by-step: macOS and Linux

Install Git, Python 3.11 or 3.12 and Node.js 22 LTS (on macOS, `xcode-select --install` gives you Git; Python and Node come from [python.org](https://www.python.org/downloads/) and [nodejs.org](https://nodejs.org/)). Then, in Terminal:

```bash
git clone https://github.com/ManishAdithya/pyq-lens.git
cd pyq-lens
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements-ocr.txt
(cd frontend && npm install && npm run build)
backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8000
```

Open **http://localhost:8000** and leave the Terminal window open while you use it.

### Or use Docker

If you already use [Docker Desktop](https://www.docker.com/products/docker-desktop/), you don't need Python or Node. From the `pyq-lens` folder:

```powershell
docker compose up --build
```

The first build takes 5–10 minutes; later starts take seconds with `docker compose up`. Open **http://localhost:8000**. Stop it with `Ctrl+C` or `docker compose down`. Your data is kept in a Docker volume called `pyqlens-data`.

---

## Use it on your phone

PYQ Lens can't be installed on a phone by itself: the part that reads papers needs Python, which phones don't run. Instead, **set it up on your laptop first**, then open it from your phone. The phone becomes a full PYQ Lens screen, and you can upload photos straight from its camera or gallery. They're read on the laptop, so the laptop has to stay on with PYQ Lens running.

The phone and the laptop need to be on the same network. Pick whichever suits you:

| Your situation | What to do |
|---|---|
| **Home Wi-Fi** | Connect both to the same Wi-Fi. |
| **College or office Wi-Fi** | These often stop devices from seeing each other. Use a hotspot instead (next two rows). |
| **Your phone's hotspot** (easiest anywhere) | Turn on the hotspot on your phone and connect the laptop to it. |
| **The laptop's hotspot** (Windows) | **Settings → Network & internet → Mobile hotspot → On**, then connect the phone to it. |

A hotspot barely uses mobile data: the traffic between your phone and laptop stays on that link. PYQ Lens doesn't need the internet to read papers.

**1. Start PYQ Lens so the phone can reach it.** Add `--host 0.0.0.0` to the usual start command:

```powershell
backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000 --host 0.0.0.0
```

(macOS/Linux: `backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8000 --host 0.0.0.0`. Docker: in `docker-compose.yml`, change `127.0.0.1:8000:7860` to `8000:7860`, then run `docker compose up`.)

If your computer asks whether to allow Python on the network, allow it (on Windows, tick **Private networks**).

**2. Find the laptop's address.**

| Computer | Run this | Look for |
|---|---|---|
| Windows | `ipconfig` | **IPv4 Address** under your Wi-Fi adapter, for example `192.168.1.23` |
| Windows, using **its own** hotspot | (nothing to run) | Almost always `192.168.137.1` |
| macOS | `ipconfig getifaddr en0` | The address it prints |
| Linux | `hostname -I` | The first address |

On an iPhone hotspot the address usually starts with `172.20.10.`; on an Android hotspot, with `192.168.` or `10.`.

**3. Open it on the phone.** In Chrome or Safari, go to `http://<that address>:8000`, for example `http://192.168.1.23:8000`.

**4. Optional: add it to your home screen.** Chrome: **⋮ → Add to Home screen**. Safari: **Share → Add to Home Screen**. It opens PYQ Lens with one tap. (The full **Install app** option only appears on the laptop itself: phones allow it only on secure `https://` sites, and a local address isn't one.)

**If the phone can't open it**

| Problem | Fix |
|---|---|
| The page doesn't load at all | Windows probably treats the network as **Public** and blocks the phone. Go to **Settings → Network & internet → Wi-Fi → (your network or hotspot) → Network profile type → Private**. |
| Still doesn't load | Check both devices are on the same network, PYQ Lens is running with `--host 0.0.0.0`, and you typed `http://` (not `https://`) and `:8000`. |
| On college or office Wi-Fi | Switch to your phone's hotspot (see above). |
| It worked yesterday but not today | The laptop's address can change when it reconnects. Run `ipconfig` again and use the new address. |

> [!WARNING]
> With `--host 0.0.0.0`, **anyone on the same network** who knows the address can open your PYQ Lens; there is no sign-in. Only do this on networks you trust, such as home Wi-Fi or your own hotspot. Without `--host 0.0.0.0` (the normal start command), only the laptop itself can open it.

---

## Using it

A first run takes about five minutes:

1. **Create a subject.** On the home page, click **New subject**, type its name (for example *Operating Systems*) and optionally its code, and click **Create and upload papers**.
2. **Add papers.** Drop files onto **Drop PDFs or photos here**, or click it to choose them.
   - **PDFs and photos:** select them all at once. Each PDF is split into one paper per exam it contains. After the pages are read, check each paper's **Exam year** (taken from its exam header, or from the file name, so `OS_2023_May.pdf` becomes *May 2023*) and the pages marked **Check**, then click **Save**.
   - **.txt files:** the year and label are filled in from the file name. Check them and click **Upload**.
   - **No file?** Click **No PDF? Paste the question text instead**.
3. **Check the questions.** In **Uploaded papers**, open a paper and fix anything the reader got wrong.
4. **Add the syllabus** in the **Syllabus** tab. This has the biggest effect on accuracy (see [Writing a good syllabus](#writing-a-good-syllabus)).
5. **Read the results** in **Overview**, **Topics** and **Repeated questions**.

Four or more years of papers give reliable patterns. With fewer, the app warns you.

**Try it without your own papers:** with PYQ Lens running, open a second terminal in the `pyq-lens` folder and run:

```powershell
backend\.venv\Scripts\python samples\make_samples.py
```
```powershell
backend\.venv\Scripts\python samples\load_samples.py
```

This adds six made-up Operating Systems papers (2019 to 2024) with planted patterns: deadlocks are asked every year, virtualization is rising, file systems are fading, and disk scheduling is due.

---

## Everyday use: start, stop, update, back up

| To… | Do this (from the `pyq-lens` folder) |
|---|---|
| **Start PYQ Lens** | `backend\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000`, then open http://localhost:8000. (macOS/Linux: `backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8000`) |
| **Stop it** | Press `Ctrl+C` in its window, or close the window. Your papers are saved. |
| **Update to the latest version** | `git pull`, then `backend\.venv\Scripts\pip install -r backend\requirements-ocr.txt` and `cd frontend; npm install; npm run build; cd ..`, then start it again. Your papers are kept. |
| **Back up your papers** | Copy the file `backend\data\pyqlens.db`. To restore, stop PYQ Lens and put the file back. |
| **Use it from your phone** | Start it with `--host 0.0.0.0` added, then open `http://<your laptop's address>:8000` on the phone. Works on home Wi-Fi or a hotspot; see [Use it on your phone](#use-it-on-your-phone). |

Everything PYQ Lens stores is in that one `pyqlens.db` file: the text of each paper and any cut-out diagrams, not the PDFs or photos themselves. Even 2,000 papers take only about 30–70 MB.

---

## If something goes wrong

| Problem | Fix |
|---|---|
| `python`, `git` or `npm` "is not recognized" | Close and reopen the terminal after installing. If Python still isn't found, run the Python installer again and tick **Add python.exe to PATH**. |
| `pip install` fails building a package | Make sure you have Python **3.11 or 3.12** (`python --version`). Newer versions may not have every package yet. |
| `npm run build` fails | Update Node.js to the current LTS from [nodejs.org](https://nodejs.org/) (`node --version` should be 22 or newer), then run step 5 again. |
| `Address already in use` / port 8000 is busy | Use another port: change `--port 8000` to `--port 8001` and open http://localhost:8001. |
| The page says it can't be reached | PYQ Lens isn't running. Start it again (see [Everyday use](#everyday-use-start-stop-update-back-up)) and keep its window open. |
| The page is blank or looks old after updating | Run `cd frontend; npm install; npm run build; cd ..`, then restart PYQ Lens and refresh the page. |
| Photos say OCR is not available | Run `backend\.venv\Scripts\pip install -r backend\requirements-ocr.txt`, then restart PYQ Lens. |
| Photos are slow, or the computer runs out of memory | See the OCR settings in [For developers → Settings](#settings): fewer threads, a smaller detection size, or one reading pass. |
| The phone can't open PYQ Lens | See [If the phone can't open it](#use-it-on-your-phone): usually the network is set to Public, or college Wi-Fi blocks devices from each other (use a hotspot). |
| Questions are split wrongly | Open the paper in the **Papers** tab and edit them. Clear, printed, well-lit pages read best. |

Still stuck? Paste the error into the [AI prompt above](#let-an-ai-set-it-up-for-you), or [open an issue](https://github.com/ManishAdithya/pyq-lens/issues).

---

## Writing a good syllabus

The Syllabus tab has the biggest effect on accuracy. Put one topic per line, with optional keywords after a colon. Lines starting with `Unit`, `Module` or `#` group the topics under them and give you the marks-by-unit chart:

```
Unit 3: Synchronization and Deadlocks
Process synchronization: critical section, semaphore, producer consumer, monitor
Deadlocks: banker's algorithm, safe state, deadlock avoidance, deadlock detection
```

Use the words your papers actually use as keywords. Without a syllabus, topics are found automatically, but their names are just keywords (for example "deadlock, banker algorithm").

Don't want to type it? The **Syllabus** tab has a prompt you can copy into an AI along with your syllabus PDF and slides: ChatGPT if you have 10 files or fewer, or another AI chat you use, and NotebookLM (up to 50 files) only if none of those will take them all to write it in this format. Check its answer before saving: an AI can miss topics or invent ones that aren't in your course.

---

## Limits to know about

- Splitting papers into questions is heuristic. Every paper can be opened and corrected in the Papers tab, and the analysis updates immediately.
- When printed question numbers are unreadable (struck through, smudged), questions are found from the layout instead: a question ends at its `[N Marks]` tag. Marks given once as `[2+1+2 Marks]` are shared out over the parts, and marks printed only after the last part (`1 a) b) c) ... [6 Marks]`) count for the whole question, so each part gets its share.
- Papers laid out as a table (**Qn No. | question | Marks | CO | BT Level**) are read row by row from the Marks column, which also recovers question numbers the photo lost. A line that wasn't read at all can't be recovered, so check those papers in the Papers tab.
- Patterns from fewer than 4 to 5 papers are weak. The app warns you when that's the case.
- Handwritten papers read poorly. Printed or digital papers work best.
- Past papers are a guide, not a guarantee. Cover the whole syllabus.

---

## For developers

### How it works

```
PDF / photo / pasted text
   │  PyMuPDF reads the text layer; RapidOCR (Tesseract as fallback) reads photos and scans
   ▼
Page grouping          photos and PDF pages split into papers by header, numbering and style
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
| Database | SQLite, one file: `backend/data/pyqlens.db` |
| Frontend | React + TypeScript + Vite, plain CSS, installable as an app |

PYQ Lens used to run as a shared website on a free server. That server had about a tenth of one CPU, so every photo or scanned page took 20–40 seconds and large scans could crash it. On your own computer the same page takes a few seconds, so PYQ Lens is now local-only. The server refuses to start on Render.

### Settings

All settings are optional. Copy [.env.example](.env.example) to `.env` and change what you need; shell variables take precedence over `.env`.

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
| `PYQ_EMBEDDINGS` | `tfidf` | `sbert` for better topic matching (`pip install -r backend/requirements-ml.txt`, ~1 GB) |

### Development

Install the test tools as well: `backend\.venv\Scripts\pip install -r backend\requirements-dev.txt`.

- **Hot reload for the screens:** start the backend as usual, then run `cd frontend; npm run dev` in a second terminal and open http://localhost:5173 (calls to `/api` go to port 8000).
- **Tests:** `cd backend; .venv\Scripts\python -m pytest`. They cover the question splitter, word-spacing fixes, page grouping, OCR extraction (including photos saved as PDFs), settings and the API end to end on the sample papers, using a temporary database.
- Run the server as a single process (plain `uvicorn app.main:app`, as the Docker image does). Analysis results are cached in memory, so with `--workers 2` or more, one worker would not see changes made through another.

### Project layout

```
backend/app/
  main.py        API routes, analysis cache, serves the built screens
  extract.py     PDF / image / text → plain text (RapidOCR or Tesseract), upright detection
  figures.py     cuts diagrams out of photos and pages
  pages.py       groups photos into papers (header, numbering, style), orders pages
  wordfix.py     puts back spaces OCR dropped ("deadlockavoidance")
  splitter.py    plain text → numbered questions with marks
  analysis.py    topic matching, trends, repeats, priority
  db.py          SQLAlchemy models (Subject → Paper → Question, Figure), SQLite
  config.py      settings
backend/tests/   unit and end-to-end tests
frontend/src/
  batchStore.ts  photo batches that keep reading while you browse
  install.ts     "Install app"
  api.ts         API client
  pages/, components/
samples/         sample paper generator and loader
demo/            demo video and GIF
```
