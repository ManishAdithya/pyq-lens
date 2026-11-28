# PYQ Lens OCR helper

Render Free has about 0.1 CPU, so reading one photo there takes 20–40 seconds. The OCR helper runs the same backend on a full CPU, where a photo takes a few seconds. The main app sends photos to it and falls back to its own (slow) reading if the helper is asleep, down, or slow to answer.

The helper runs in OCR-only mode (`PYQ_OCR_ONLY=1`):

- Only `/api/health` and `/api/ocr` exist. Every other path returns 404.
- There is no database. Photos are read and discarded.
- Every `/api/ocr` request must carry a valid Neon Auth token. The helper refuses to start without `NEON_AUTH_BASE_URL` and `NEON_AUTH_JWKS_URL`.

## Deploy on Modal (recommended, free credit)

Modal's free Starter plan includes $30 of compute a month. The helper uses 1 core and 2 GiB, only while reading and for 2 minutes after, so that credit covers thousands of photos.

Run these from the repository root:

```powershell
backend\.venv\Scripts\pip install modal
```
```powershell
backend\.venv\Scripts\modal setup
```
```powershell
backend\.venv\Scripts\modal deploy ocr-helper/modal_app.py
```

1. `modal setup` opens the browser to log in. You only need to do it once.
2. `modal deploy` reads `NEON_AUTH_BASE_URL` and `NEON_AUTH_JWKS_URL` from `.env.local`, builds the image (a few minutes the first time), and prints a URL ending in `.modal.run`.
3. On Render, go to **pyq-lens → Environment**, set `OCR_SERVICE_URL` to that URL, and save.

To check it, open `<url>/api/health`. It should show `"ocr_only": true` and `"ocr_engine": "rapidocr"`.

To update the helper after code changes, run `modal deploy ocr-helper/modal_app.py` again.

## Any other Docker host

[`Dockerfile`](Dockerfile) builds the helper straight from GitHub. Set `NEON_AUTH_BASE_URL`, `NEON_AUTH_JWKS_URL`, `CORS_ORIGINS=https://pyq-lens.onrender.com` and `PYQ_OCR_THREADS` (the number of CPUs) at runtime. It listens on `$PORT`.
