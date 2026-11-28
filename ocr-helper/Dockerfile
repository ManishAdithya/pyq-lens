# PYQ Lens OCR helper as a plain Docker image, for any container host
# (Google Cloud Run, a paid Hugging Face Space, a VPS ...). For Modal, use
# modal_app.py instead.
#
# Builds straight from the GitHub repo and runs the app in OCR-only mode:
# only /api/health and /api/ocr answer, nothing touches a database, and every
# /api/ocr call must carry a valid Neon sign-in token. Set at runtime:
#   NEON_AUTH_BASE_URL, NEON_AUTH_JWKS_URL  (same as the main app)
#   CORS_ORIGINS=https://pyq-lens.onrender.com
#   PYQ_OCR_THREADS=<number of CPUs>
# The port comes from $PORT (Cloud Run sets 8080), defaulting to 7860.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PYQ_OCR_ONLY=1 PYQ_DATA_DIR=/tmp/pyq PORT=7860

# git to fetch the code; libgl1/libglib2.0-0 for OpenCV (used by RapidOCR).
RUN apt-get update \
 && apt-get install -y --no-install-recommends git libgl1 libglib2.0-0 \
 && rm -rf /var/lib/apt/lists/*

ARG REPO=https://github.com/ManishAdithya/pyq-lens.git
ARG REF=main
RUN git clone --depth 1 --branch "$REF" "$REPO" /src

WORKDIR /src/backend
RUN pip install --no-cache-dir -r requirements-ocr.txt

RUN useradd -m -u 1000 user && mkdir -p /tmp/pyq && chown -R user /tmp/pyq
USER user

EXPOSE 7860
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port \"${PORT}\""]
