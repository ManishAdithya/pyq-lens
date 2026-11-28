# ---- 1. build the React app
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- 2. Python API + OCR, serving the built app
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    FRONTEND_DIST=/app/frontend/dist PYQ_DATA_DIR=/data PORT=7860
# libgl1 + libglib2.0-0 are what OpenCV (used by RapidOCR) needs at runtime;
# Tesseract stays as a fallback OCR engine.
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 tesseract-ocr tesseract-ocr-eng \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app/backend
COPY backend/requirements.txt backend/requirements-ocr.txt ./
RUN pip install --no-cache-dir -r requirements-ocr.txt
COPY backend/app ./app
COPY --from=web /web/dist /app/frontend/dist
RUN mkdir -p /data && useradd -m -u 1000 app && chown -R app /data
USER app
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
