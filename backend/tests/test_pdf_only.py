"""The shared website's PDF-only mode (PYQ_PDF_ONLY=1): photos are turned away."""

import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def run(code: str, **env) -> str:
    """Run in a fresh interpreter: config is read once at import time."""
    data = tempfile.mkdtemp(prefix="pyqlens-pdfonly-")
    full_env = {
        **os.environ, "PYQ_DATA_DIR": data, "DATABASE_URL": "", "NEON_AUTH_BASE_URL": "", "NEON_AUTH_JWKS_URL": "",
        "FRONTEND_DIST": os.path.join(data, "none"), **env,
    }
    out = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(code)], cwd=BACKEND, env=full_env,
        capture_output=True, text=True, timeout=120,
    )
    return out.stdout + out.stderr


CHECKS = """
    import io
    from fastapi.testclient import TestClient
    from PIL import Image
    from app.main import app

    buf = io.BytesIO()
    Image.new("RGB", (40, 20), "white").save(buf, "PNG")
    png = buf.getvalue()
    with TestClient(app) as c:
        print("photos", c.get("/api/health").json()["photos"])
        sid = c.post("/api/subjects", json={"name": "S"}).json()["id"]
        r = c.post(f"/api/subjects/{sid}/papers", data={"year": "2024"}, files={"file": ("p.png", png, "image/png")})
        print("upload-photo", r.status_code, "PDF" in r.text)
        r = c.post(f"/api/subjects/{sid}/read", files={"file": ("p.jpg", png, "image/jpeg")})
        print("read-photo", r.status_code)
        r = c.post(f"/api/subjects/{sid}/papers", data={"year": "2024"},
                   files={"file": ("p.txt", b"1. Explain paging. [5]", "text/plain")})
        print("upload-text", r.status_code)
"""


def test_shared_website_turns_photos_away_but_takes_text_and_pdfs():
    out = run(CHECKS, PYQ_PDF_ONLY="1")
    assert "photos False" in out, out
    assert "upload-photo 415 True" in out and "read-photo 415" in out, out
    assert "upload-text 201" in out, out


def test_photos_still_work_on_your_own_computer():
    out = run(CHECKS, PYQ_PDF_ONLY="0")
    assert "photos True" in out, out
    assert "upload-photo 415" not in out and "read-photo 415" not in out, out
