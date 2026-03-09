from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from forvix.core.config import get_settings
from forvix.core.logging import configure_logging
from forvix.db.session import dispose_engine
from forvix.modules.tasks.queue import create_redis_client


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings)

    redis = create_redis_client()

    app.state.redis = redis

    try:
        yield
    finally:
        await redis.aclose()
        await dispose_engine()
