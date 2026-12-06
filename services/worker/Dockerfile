# syntax=docker/dockerfile:1

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY packages/calendar_core/pyproject.toml ./packages/calendar_core/pyproject.toml
COPY packages/calendar_core/calendar_core ./packages/calendar_core/calendar_core
COPY services/worker/requirements.txt ./services/worker/requirements.txt

RUN pip install --no-cache-dir -r ./services/worker/requirements.txt \
    && pip install --no-cache-dir ./packages/calendar_core

COPY services/worker ./services/worker

RUN useradd --create-home --uid 10002 worker \
    && chown -R worker:worker /app
USER worker

WORKDIR /app/services/worker

CMD ["python", "-m", "worker.main"]
