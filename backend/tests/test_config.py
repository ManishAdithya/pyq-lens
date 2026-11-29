"""Settings that depend on where the app runs (checked in a fresh process)."""

import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def setting(name: str, **env: str) -> str:
    """Value of app.config.<name> in a fresh process with these variables."""
    drop = ("RENDER", "PYQ_HOSTED_NOTICE", "PYQ_OCR_THREADS", "PYQ_PDF_ONLY")
    full_env = {k: v for k, v in os.environ.items() if k not in drop}
    full_env.update(DATABASE_URL="", NEON_AUTH_BASE_URL="", NEON_AUTH_JWKS_URL="", **env)
    out = subprocess.run(
        [sys.executable, "-c", f"from app.config import {name}; print({name})"],
        cwd=BACKEND, env=full_env, capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


def test_notice_is_off_for_a_local_copy():
    assert setting("HOSTED_NOTICE") == "False"


def test_notice_can_be_switched_on_or_off():
    assert setting("HOSTED_NOTICE", PYQ_HOSTED_NOTICE="1") == "True"
    assert setting("HOSTED_NOTICE", PYQ_HOSTED_NOTICE="0") == "False"


def test_photos_are_accepted_locally_unless_switched_off():
    assert setting("PDF_ONLY") == "False"
    assert setting("PDF_ONLY", PYQ_PDF_ONLY="1") == "True"


def test_ocr_uses_the_computers_cores_locally():
    expected = min(8, os.cpu_count() or 1)
    assert setting("OCR_THREADS") == str(expected)
    assert setting("OCR_THREADS", PYQ_OCR_THREADS="2") == "2"
