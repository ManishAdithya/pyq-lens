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
_load_dotenv(BASE_DIR.parent / ".env.local")
DATA_DIR = Path(os.getenv("PYQ_DATA_DIR", BASE_DIR / "data"))
ON_RENDER = os.getenv("RENDER") == "true"


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if ON_RENDER and not url.startswith(("postgres://", "postgresql://", "postgresql+psycopg://")):
        raise RuntimeError("Set DATABASE_URL to a Postgres connection string on Render.")
    if not url:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{(DATA_DIR / 'pyqlens.db').as_posix()}"
    # Neon / Supabase hand out postgres:// or postgresql:// URLs; SQLAlchemy
    # needs the driver spelled out to use psycopg 3.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


DATABASE_URL = _database_url()

NEON_AUTH_BASE_URL = os.getenv("NEON_AUTH_BASE_URL", "").strip().rstrip("/")
NEON_AUTH_JWKS_URL = os.getenv("NEON_AUTH_JWKS_URL", "").strip()
if (ON_RENDER or not DATABASE_URL.startswith("sqlite:") or NEON_AUTH_BASE_URL) and not (
    NEON_AUTH_BASE_URL and NEON_AUTH_JWKS_URL
):
    raise RuntimeError("Set NEON_AUTH_BASE_URL and NEON_AUTH_JWKS_URL to use private workspaces.")

# ---- OCR helper ---------------------------------------------------------
# PYQ_OCR_ONLY=1 runs this app as an OCR helper: only /api/health and
# /api/ocr answer, nothing touches a database. The main app (OCR_SERVICE_URL)
# sends photos to it when it has more CPU than the main server (e.g. a free
# Modal container next to Render Free; see ocr-helper/).
OCR_ONLY = os.getenv("PYQ_OCR_ONLY", "").strip().lower() in ("1", "true", "yes")
OCR_SERVICE_URL = os.getenv("OCR_SERVICE_URL", "").strip().rstrip("/")
if OCR_ONLY and not (NEON_AUTH_BASE_URL and NEON_AUTH_JWKS_URL) and os.getenv("PYQ_OCR_ALLOW_ANON") != "1":
    # An OCR helper reachable on the internet must only serve signed-in users.
    raise RuntimeError("An OCR helper needs NEON_AUTH_BASE_URL and NEON_AUTH_JWKS_URL to check sign-ins.")
# ONNX threads per OCR run. Render Free has a fraction of one CPU (keep 1); a
# Modal core is 2 vCPUs (set 2). On your own computer use its cores (up to 8):
# a photo that takes ~28 s on one thread takes ~6 s on eight, same text.
_default_threads = 1 if ON_RENDER else min(8, os.cpu_count() or 1)
OCR_THREADS = max(1, int(os.getenv("PYQ_OCR_THREADS", "") or _default_threads))

# The shared website asks people to accept its limits (slow photo reading,
# free-plan hosting) before using it. A copy run on someone's own computer
# has none of those, so it skips the notice. On by default only on Render.
_notice = os.getenv("PYQ_HOSTED_NOTICE", "").strip().lower()
HOSTED_NOTICE = _notice in ("1", "true", "yes") if _notice else ON_RENDER

# Photos take 20-40 s each on the shared website (a fraction of one CPU), so
# it accepts PDFs (and .txt / pasted text) only. A copy on someone's own
# computer reads a photo in 5-10 s and keeps accepting them. On by default only
# on Render; PYQ_PDF_ONLY=1 / 0 overrides.
_pdf_only = os.getenv("PYQ_PDF_ONLY", "").strip().lower()
PDF_ONLY = _pdf_only in ("1", "true", "yes") if _pdf_only else ON_RENDER

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "15"))

# Most files (e.g. phone photos of pages) accepted for a single paper.
MAX_PAGES = int(os.getenv("MAX_PAGES", "30"))

# Optional path to the tesseract binary (Windows installs often aren't on PATH).
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()

# Memory controls for small servers (Render Free has 512 MB). Text detection on
# a large photo is what spikes memory; capping the size it runs at keeps the
# peak down while recognition still reads the full-resolution crops.
#   PYQ_OCR_DET_SIDE  longest side for text detection, e.g. 1024 (0 = no cap)
#   PYQ_OCR_REC_BATCH lines recognised per batch (smaller = less memory)
OCR_DET_SIDE = int(os.getenv("PYQ_OCR_DET_SIDE", "0") or 0)
OCR_REC_BATCH = int(os.getenv("PYQ_OCR_REC_BATCH", "0") or 0)
# Small photos are read twice (different size and margin) and merged, which
# catches lines at the photo's edge. On a slow CPU (Render Free: 0.1 CPU) set
# PYQ_OCR_PASSES=1 to halve the time per photo.
OCR_PASSES = 1 if os.getenv("PYQ_OCR_PASSES", "2").strip() == "1" else 2

# "tfidf" (default, lightweight) or "sbert" (needs requirements-ml.txt).
EMBEDDINGS = os.getenv("PYQ_EMBEDDINGS", "tfidf").strip().lower()

# Built frontend to serve at "/" (the Docker image puts it here).
FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", BASE_DIR.parent / "frontend" / "dist"))

CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
