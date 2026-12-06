from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from calendar_core.config import get_settings
from calendar_core.db import engine

from .api.v1.router import router as api_router
from .middleware import install_middleware

logging.basicConfig(
    level="INFO",
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.upload_dir_path.mkdir(parents=True, exist_ok=True)
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    logger.info("[api] started on port %s", settings.port)
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(
    title="Plans API",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/api/docs" if settings.environment == "dev" else None,
    redoc_url=None,
    openapi_url="/api/openapi.json" if settings.environment == "dev" else None,
)
install_middleware(app, settings)
app.include_router(api_router, prefix="/api/v1")
app.mount(
    "/uploads",
    StaticFiles(directory=settings.upload_dir_path),
    name="uploads",
)


@app.get("/healthz", tags=["system"])
async def healthz() -> dict:
    return {"status": "ok", "service": "api"}


@app.get("/readyz", tags=["system"])
async def readyz() -> dict:
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    return {"status": "ready", "service": "api"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
        server_header=False,
        proxy_headers=settings.trust_proxy,
    )
