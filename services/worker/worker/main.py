from __future__ import annotations

import asyncio
import logging

from calendar_core.config import get_settings
from calendar_core.db import engine

from .bot import start_runtime, stop_runtime

logging.basicConfig(
    level="INFO",
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    settings = get_settings()
    runtime = await start_runtime(settings)
    logger.info("[worker] started")
    try:
        while True:
            await asyncio.sleep(3600)
    except asyncio.CancelledError:
        pass
    finally:
        await stop_runtime(runtime)
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
