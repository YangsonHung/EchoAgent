from typing import cast

from redis.asyncio import Redis

from forvix.core.config import get_settings


def get_celery_broker_url() -> str:
    settings = get_settings()
    return settings.redis.url


def create_redis_client() -> Redis:
    settings = get_settings()
    return cast(
        Redis,
        Redis.from_url(
            settings.redis.url,
            encoding="utf-8",
            decode_responses=True,
        ),
    )
