# syntax=docker/dockerfile:1

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PORT=8000 \
    UPLOAD_DIR=/data/uploads

WORKDIR /app

# Shared package first so dependency installation is cached independently
# from the API source.
COPY packages/calendar_core/pyproject.toml ./packages/calendar_core/pyproject.toml
COPY packages/calendar_core/calendar_core ./packages/calendar_core/calendar_core
COPY services/api/requirements.txt ./services/api/requirements.txt

RUN pip install --no-cache-dir -r ./services/api/requirements.txt \
    && pip install --no-cache-dir ./packages/calendar_core

COPY services/api ./services/api

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /data/uploads \
    && chown -R appuser:appuser /app /data
USER appuser

WORKDIR /app/services/api

EXPOSE 8000
VOLUME ["/data"]

HEALTHCHECK --interval=30s --timeout=3s --start-period=25s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/readyz', timeout=2)" || exit 1

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --no-server-header"]
