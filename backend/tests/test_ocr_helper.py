"""The app in OCR-helper mode: only /api/health and /api/ocr exist."""

import os
import subprocess
import sys
import textwrap
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def run(code: str, **env) -> str:
    """Run in a fresh interpreter: config is read once at import time."""
    full_env = {**os.environ, "PYQ_OCR_ONLY": "1", **env}
    out = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(code)], cwd=BACKEND, env=full_env,
        capture_output=True, text=True, timeout=120,
    )
    return out.stdout + out.stderr


def test_helper_serves_only_ocr_and_health():
    out = run(
        """
        from fastapi.testclient import TestClient
        from app.main import app
        with TestClient(app) as c:
            print("health", c.get("/api/health").json()["ocr_only"])
            print("ocr", c.post("/api/ocr", files={"file": ("a.txt", b"1. Explain paging. [5]", "text/plain")}).status_code)
            print("subjects", c.get("/api/subjects").status_code)
            print("analysis", c.get("/api/subjects/1/analysis").status_code)
        """,
        PYQ_OCR_ALLOW_ANON="1",
    )
    assert "health True" in out and "ocr 200" in out, out
    assert "subjects 404" in out and "analysis 404" in out, out


def test_helper_refuses_to_start_without_sign_in_checks():
    out = run("import app.main", NEON_AUTH_BASE_URL="", NEON_AUTH_JWKS_URL="")
    assert "needs NEON_AUTH_BASE_URL" in out, out
