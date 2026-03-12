from __future__ import annotations

import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest
from starlette.requests import Request

from forvix.modules.streaming import router as streaming_router


@pytest.mark.asyncio
async def test_stream_events_flushes_initial_keepalive_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def allow_access(*_args: object, **_kwargs: object) -> None:
        return None

    async def idle_subscription(*_args: object, **_kwargs: object):
        await asyncio.sleep(60)
        if False:  # pragma: no cover
            yield ""

    monkeypatch.setattr(streaming_router, "ensure_stream_access", allow_access)
    monkeypatch.setattr(
        streaming_router,
        "subscribe_to_conversation_events",
        idle_subscription,
    )

    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": f"/api/v1/conversations/{uuid4()}/events",
            "headers": [],
            "app": SimpleNamespace(state=SimpleNamespace(redis=object())),
        }
    )

    response = await streaming_router.stream_conversation_events(uuid4(), request)

    assert response.media_type == "text/event-stream"
    assert response.headers["x-accel-buffering"] == "no"

    first_chunk = await asyncio.wait_for(anext(response.body_iterator), timeout=1)
    assert first_chunk == streaming_router.SSE_KEEPALIVE_FRAME

    await response.body_iterator.aclose()
