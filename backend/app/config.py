"""Runtime settings, all read from environment variables (see .env.example)."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Read KEY=value lines without overriding existing settings."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(BASE_DIR.parent / ".env")

# PYQ Lens runs on your own computer only. The hosted version (Render + Neon
# sign-in) was removed: on a free server a photo took 20-40 s to read, here it
# takes a few seconds. Refuse to start on Render, so an old deploy hook can't
# put an open, sign-in-free copy on the internet.
if os.getenv("RENDER") == "true":
    raise RuntimeError("PYQ Lens is local-only now; run it on your own computer (see README).")

# Everything is stored in one SQLite file on this computer.
DATA_DIR = Path(os.getenv("PYQ_DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_URL = f"sqlite:///{(DATA_DIR / 'pyqlens.db').as_posix()}"

# ONNX threads per OCR run: use the computer's cores (up to 8). A photo that
# takes ~28 s on one thread takes ~6 s on eight, with the same text.
OCR_THREADS = max(1, int(os.getenv("PYQ_OCR_THREADS", "") or min(8, os.cpu_count() or 1)))

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "15"))

# Most files (e.g. phone photos of pages) accepted for a single paper.
MAX_PAGES = int(os.getenv("MAX_PAGES", "30"))

# Optional path to the tesseract binary (Windows installs often aren't on PATH).
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()

# Memory controls for computers with little RAM. Text detection on a large
# photo is what spikes memory; capping the size it runs at keeps the peak down
# while recognition still reads the full-resolution crops.
#   PYQ_OCR_DET_SIDE  longest side for text detection, e.g. 1024 (0 = no cap)
#   PYQ_OCR_REC_BATCH lines recognised per batch (smaller = less memory)
OCR_DET_SIDE = int(os.getenv("PYQ_OCR_DET_SIDE", "0") or 0)
OCR_REC_BATCH = int(os.getenv("PYQ_OCR_REC_BATCH", "0") or 0)
# Small photos are read twice (different size and margin) and merged, which
# catches lines at the photo's edge. On a slow computer set PYQ_OCR_PASSES=1 to
# halve the time per photo.
OCR_PASSES = 1 if os.getenv("PYQ_OCR_PASSES", "2").strip() == "1" else 2

# "tfidf" (default, lightweight) or "sbert" (needs requirements-ml.txt).
EMBEDDINGS = os.getenv("PYQ_EMBEDDINGS", "tfidf").strip().lower()

# Built frontend to serve at "/" (the Docker image puts it here).
FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", BASE_DIR.parent / "frontend" / "dist"))
