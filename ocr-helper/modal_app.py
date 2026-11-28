"""PYQ Lens OCR helper on Modal (https://modal.com).

Render Free has ~0.1 CPU, so reading a photo there takes 20-40 s. This runs
the same backend in OCR-only mode on a full CPU core, so a photo takes a few
seconds. Only /api/health and /api/ocr answer; there is no database, nothing
is stored, and every /api/ocr call must carry a valid Neon sign-in token.

Deploy from the repository root:

    pip install modal
    modal setup                                # once: log in
    modal deploy ocr-helper/modal_app.py

The URL it prints ends in .modal.run. Put it in OCR_SERVICE_URL on Render.

NEON_AUTH_BASE_URL and NEON_AUTH_JWKS_URL are read from your shell or from
.env / .env.local in the repo (as written by `neon deploy`). They are public
URLs, not secrets. CORS_ORIGINS defaults to the Render site.

Cost on Modal's free plan ($30/month credit): a container uses 1 core and
2 GiB while busy and for 2 minutes after the last photo, then shuts down.
That is a fraction of a cent per batch of photos. At most 3 containers run
at once, which caps spending during busy periods.
"""

import os
from pathlib import Path

import modal

REPO = Path(__file__).resolve().parent.parent
BACKEND = REPO / "backend"


def _setting(name: str, default: str = "") -> str:
    """Shell first, then .env, then .env.local (same order as the app)."""
    if os.environ.get(name):
        return os.environ[name].strip()
    for env_file in (REPO / ".env", REPO / ".env.local"):
        if env_file.is_file():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                key, sep, value = line.strip().partition("=")
                if sep and key.strip() == name and value.strip():
                    return value.strip().strip('"').strip("'")
    return default


def _requirements() -> list[str]:
    """Pinned packages from requirements.txt + requirements-ocr.txt."""
    packages = []
    for name in ("requirements.txt", "requirements-ocr.txt"):
        for line in (BACKEND / name).read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line and not line.startswith("-"):
                packages.append(line)
    return packages


AUTH_BASE = _setting("NEON_AUTH_BASE_URL")
AUTH_JWKS = _setting("NEON_AUTH_JWKS_URL")
if not (AUTH_BASE and AUTH_JWKS):
    raise SystemExit(
        "Set NEON_AUTH_BASE_URL and NEON_AUTH_JWKS_URL (in your shell or .env.local) before deploying: "
        "the helper only serves signed-in PYQ Lens users."
    )

image = (
    modal.Image.debian_slim(python_version="3.11")
    # OpenCV (used by RapidOCR) needs these at runtime.
    .apt_install("libgl1", "libglib2.0-0")
    .pip_install(*_requirements())
    .env(
        {
            "PYQ_OCR_ONLY": "1",
            "PYQ_OCR_THREADS": "2",  # 1 Modal core = 2 vCPU
            "PYQ_DATA_DIR": "/tmp/pyq",
            "NEON_AUTH_BASE_URL": AUTH_BASE,
            "NEON_AUTH_JWKS_URL": AUTH_JWKS,
            "CORS_ORIGINS": _setting("CORS_ORIGINS", "https://pyq-lens.onrender.com"),
        }
    )
    .add_local_dir(str(BACKEND / "app"), remote_path="/root/backend/app")
)

app = modal.App("pyq-lens-ocr", image=image)


@app.function(
    cpu=1.0,  # one physical core
    memory=2048,  # MiB; OCR peaks well under this
    scaledown_window=120,  # stay warm 2 min after the last photo, then stop billing
    timeout=300,
    max_containers=3,  # caps spend if many people upload at once
)
@modal.concurrent(max_inputs=4)  # photos are OCR'd one at a time per container anyway
@modal.asgi_app()
def web():
    import sys

    sys.path.insert(0, "/root/backend")
    from app.main import app as fastapi_app

    return fastapi_app
