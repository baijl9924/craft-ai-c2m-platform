# Multi-stage build for Craft AI Co-Creation & C2M Platform (MIT License)

# Stage 1: Build React + TypeScript + Vite SPA
FROM node:22-slim AS frontend-builder
WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY frontend/ ./
RUN npm run build

# Stage 2: FastAPI + Uvicorn serving /api/v1/*, built SPA at /, and /static/ip-*
FROM python:3.12-slim AS runtime
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CRAFT_PLATFORM_ROOT=/app \
    CRAFT_DB_PATH=/app/data/craft_platform.db

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/ ./backend/
COPY config/ ./config/
COPY ip_pipeline/ ./ip_pipeline/
COPY docs/ ./docs/
COPY scripts/ ./scripts/
COPY README.md LICENSE ./
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

RUN mkdir -p /app/data

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)" || exit 1

WORKDIR /app/backend
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
