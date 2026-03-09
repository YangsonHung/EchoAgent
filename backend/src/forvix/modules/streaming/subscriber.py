from __future__ import annotations

from collections.abc import AsyncIterator

from redis.asyncio import Redis

from forvix.modules.streaming.publisher import build_stream_channel


async def subscribe_to_conversation_events(
    redis: Redis,
    conversation_id: str,
) -> AsyncIterator[str]:
    pubsub = redis.pubsub()
    channel = build_stream_channel(conversation_id)
    await pubsub.subscribe(channel)
    try:
        async for message in pubsub.listen():
            if message.get("type") != "message":
                continue
            data = message.get("data")
            if data is None:
                continue
            yield str(data)
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()
