"""Settings, each checked in a fresh process (app.config reads them on import)."""

import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def run_config(code: str, **env: str) -> subprocess.CompletedProcess:
    full_env = {k: v for k, v in os.environ.items() if k not in ("RENDER", "PYQ_OCR_THREADS")}
    full_env.update(env)
    return subprocess.run(
        [sys.executable, "-c", f"from app import config; {code}"],
        cwd=BACKEND, env=full_env, capture_output=True, text=True,
    )


def test_ocr_uses_the_computers_cores():
    expected = min(8, os.cpu_count() or 1)
    assert run_config("print(config.OCR_THREADS)").stdout.strip() == str(expected)
    assert run_config("print(config.OCR_THREADS)", PYQ_OCR_THREADS="2").stdout.strip() == "2"


def test_data_is_always_a_local_sqlite_file(tmp_path):
    # A leftover Neon DATABASE_URL (e.g. in .env.local) is ignored.
    out = run_config(
        "print(config.DATABASE_URL)", PYQ_DATA_DIR=str(tmp_path), DATABASE_URL="postgresql://user@example/neondb"
    )
    assert out.stdout.strip() == f"sqlite:///{(tmp_path / 'pyqlens.db').as_posix()}"


def test_refuses_to_run_on_render():
    # So an old Render deploy can't publish an open, sign-in-free copy.
    out = run_config("print('started')", RENDER="true")
    assert out.returncode != 0 and "local-only" in out.stderr
