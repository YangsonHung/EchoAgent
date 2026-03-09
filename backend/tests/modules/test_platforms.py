from __future__ import annotations

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.user import User
from forvix.modules.platforms.mock_adapter import MockPlatformAdapter
from tests.helpers.auth import register_and_login
from tests.helpers.factories import create_platform_connection


@pytest.mark.asyncio
async def test_mock_adapter_lists_conversations(
    client,
    session: AsyncSession,
) -> None:
    await register_and_login(client, email="platforms@example.com")
    result = await session.execute(select(User).where(User.email == "platforms@example.com"))
    user = result.scalar_one()
    connection = await create_platform_connection(session, user.id, platform="wechat")

    adapter = MockPlatformAdapter()
    conversations = await adapter.list_conversations(connection)

    assert len(conversations) == 1
    assert conversations[0].remote_conversation_id == "wechat-demo"


@pytest.mark.asyncio
async def test_mock_adapter_fetch_and_send(
    client,
    session: AsyncSession,
) -> None:
    await register_and_login(client, email="platforms-send@example.com")
    result = await session.execute(select(User).where(User.email == "platforms-send@example.com"))
    user = result.scalar_one()
    connection = await create_platform_connection(session, user.id, platform="xiaohongshu")

    adapter = MockPlatformAdapter()
    fetch_result = await adapter.fetch_messages(connection, "conv-1", "incremental", None)
    send_result = await adapter.send_reply(connection, "conv-1", "hello", "dedupe-key")

    assert fetch_result.next_cursor == "xiaohongshu:conv-1:0"
    assert send_result.status == "sent"
    assert send_result.remote_message_id is not None
