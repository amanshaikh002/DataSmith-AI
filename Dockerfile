# ── Stage 1: Build React frontend ──────────────────────────────────────────────
FROM node:20-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ── Stage 2: Python backend + serve static ─────────────────────────────────────
FROM python:3.11-slim

WORKDIR /app

# System deps:
#   ffmpeg       → required by openai-whisper for audio decoding
#   libsm6 / libxext6 / libgl1 → required by EasyOCR / OpenCV
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsm6 \
    libxext6 \
    libgl1 \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps (CPU-only torch to keep image small)
COPY backend/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip setuptools wheel
# openai-whisper uses legacy setup.py that needs pkg_resources at build time.
# --no-build-isolation makes it use the host setuptools instead of an isolated env.
RUN pip install --no-cache-dir --no-build-isolation "openai-whisper==20240930"
RUN pip install --no-cache-dir -r requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cpu

# Pre-download Whisper "base" model so first audio request doesn't cold-start.
# Model is cached to /root/.cache/whisper/ inside the image (~150MB).
RUN python -c "import whisper; whisper.load_model('base'); print('Whisper model cached')"

# Copy application code
COPY backend/app/ ./app/

# Copy compiled React build into /app/static (served by FastAPI)
COPY --from=frontend-build /app/frontend/dist ./static/

ENV PORT=8000

EXPOSE $PORT

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
