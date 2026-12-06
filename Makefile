VENV ?= .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: install migrate api worker web build up down logs ps check clean

install:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r services/api/requirements.txt -r services/worker/requirements.txt -e packages/calendar_core
	cd services/web && npm ci

migrate:
	cd services/api && ../../$(PYTHON) -m alembic upgrade head

api:
	cd services/api && ../../$(PYTHON) -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

worker:
	cd services/worker && ../../$(PYTHON) -m worker.main

web:
	cd services/web && npm run dev

build:
	cd services/web && npm run build

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

ps:
	docker compose ps

check:
	$(PYTHON) -m compileall -q packages services/api/app services/worker/worker
	cd services/web && npm run build
	docker compose config >/dev/null

clean:
	rm -rf services/web/static services/web/.svelte-kit $(VENV)
