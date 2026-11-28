# PYQ Lens OCR helper for a Hugging Face Space (Docker SDK, free CPU: 2 vCPU, 16 GB).
#
# Builds straight from the GitHub repo and runs the app in OCR-only mode:
# only /api/health and /api/ocr answer, nothing touches a database, and every
# /api/ocr call must carry a valid Neon sign-in token (set the variables listed
# in README.md under the Space's Settings).
#
# To pick up new code from GitHub: Space Settings -> Factory rebuild.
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

# Spaces run containers as user 1000.
RUN useradd -m -u 1000 user && mkdir -p /tmp/pyq && chown -R user /tmp/pyq
USER user

EXPOSE 7860
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port 7860"]
