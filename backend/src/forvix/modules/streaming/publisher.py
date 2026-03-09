from __future__ import annotations

from redis.asyncio import Redis

from forvix.core.config import get_settings
from forvix.modules.streaming.schemas import StreamEvent


def build_stream_channel(conversation_id: str) -> str:
    settings = get_settings()
    return f"{settings.stream.redis_channel_prefix}:{conversation_id}:stream"


async def publish_stream_event(redis: Redis | None, event: StreamEvent) -> None:
    if redis is None:
        return
    await redis.publish(build_stream_channel(str(event.conversation_id)), event.model_dump_json())
