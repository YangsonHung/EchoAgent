from __future__ import annotations

import json

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.user import User
from forvix.modules.platforms.wechat_adapter import WechatPlatformAdapter
from tests.helpers.auth import register_and_login
from tests.helpers.factories import create_platform_connection


@pytest.mark.asyncio
async def test_wechat_adapter_send_reply_calls_bridge_endpoint(
    client,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await register_and_login(client, email="wechat-adapter@example.com")
    result = await session.execute(select(User).where(User.email == "wechat-adapter@example.com"))
    user = result.scalar_one()
    connection = await create_platform_connection(
        session,
        user.id,
        platform="wechat",
        rpc_base_url="http://bridge.local:8765",
        rpc_auth_type="bearer",
        rpc_auth_secret_ref="WECHAT_RPC_TOKEN",
    )
    monkeypatch.setenv("WECHAT_RPC_TOKEN", "rpc-token-value")

    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers.get("Authorization")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            status_code=200,
            json={
                "remote_message_id": "wx-remote-msg-1",
                "status": "sent",
                "raw_payload": {"bridge": "ok"},
            },
        )

    transport = httpx.MockTransport(handler)
    adapter = WechatPlatformAdapter(
        client_factory=lambda timeout: httpx.AsyncClient(
            transport=transport,
            timeout=timeout,
        )
    )

    result_payload = await adapter.send_reply(
        connection=connection,
        remote_conversation_id="客户A",
        content="你好，收到你的消息了",
        dedupe_key="reply-job-1",
    )

    assert captured["url"] == "http://bridge.local:8765/messages/send"
    assert captured["authorization"] == "Bearer rpc-token-value"
    assert captured["body"] == {
        "remote_conversation_id": "客户A",
        "content": "你好，收到你的消息了",
        "dedupe_key": "reply-job-1",
    }
    assert result_payload.status == "sent"
    assert result_payload.remote_message_id == "wx-remote-msg-1"
    assert result_payload.raw_payload == {"bridge": "ok"}


@pytest.mark.asyncio
async def test_wechat_adapter_send_reply_requires_bearer_env_token(
    client,
    session: AsyncSession,
) -> None:
    await register_and_login(client, email="wechat-adapter-missing-token@example.com")
    result = await session.execute(
        select(User).where(User.email == "wechat-adapter-missing-token@example.com")
    )
    user = result.scalar_one()
    connection = await create_platform_connection(
        session,
        user.id,
        platform="wechat",
        rpc_base_url="http://bridge.local:8765",
        rpc_auth_type="bearer",
        rpc_auth_secret_ref="WECHAT_RPC_MISSING_TOKEN",
    )
    adapter = WechatPlatformAdapter()

    with pytest.raises(
        RuntimeError,
        match="Missing wechat rpc bearer token",
    ):
        await adapter.send_reply(
            connection=connection,
            remote_conversation_id="客户A",
            content="你好",
            dedupe_key="reply-job-2",
        )
