from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.user import User
from tests.helpers.auth import register_and_login
from tests.helpers.factories import (
    create_agent_profile,
    create_conversation,
    create_message,
    create_platform_connection,
)


@pytest.mark.asyncio
async def test_list_conversations_returns_user_conversations(
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    token = await register_and_login(client, email="convos@example.com")
    result = await session.execute(select(User).where(User.email == "convos@example.com"))
    user = result.scalar_one()
    await create_conversation(session, user.id, title="Newest")
    await create_conversation(session, user.id, title="Older")

    response = await client.get(
        "/api/v1/conversations",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_get_conversation_detail_returns_messages(
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    token = await register_and_login(client, email="detail@example.com")
    result = await session.execute(select(User).where(User.email == "detail@example.com"))
    user = result.scalar_one()
    conversation = await create_conversation(session, user.id)
    await create_message(session, conversation.id, content="Hello")
    await create_message(
        session,
        conversation.id,
        content="World",
        role="assistant",
        sender_type="agent",
    )

    response = await client.get(
        f"/api/v1/conversations/{conversation.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["conversation"]["id"] == str(conversation.id)
    assert [message["content"] for message in payload["messages"]] == ["Hello", "World"]


@pytest.mark.asyncio
async def test_manual_message_is_blocked_when_auto_reply_enabled(
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    token = await register_and_login(client, email="auto@example.com")
    result = await session.execute(select(User).where(User.email == "auto@example.com"))
    user = result.scalar_one()
    conversation = await create_conversation(session, user.id)
    await create_agent_profile(session, user.id, auto_reply_enabled=True)
    await create_platform_connection(session, user.id)

    response = await client.post(
        f"/api/v1/conversations/{conversation.id}/messages",
        headers={"Authorization": f"Bearer {token}"},
        json={"content": "Manual reply"},
    )

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "AUTO_REPLY_ENABLED"


@pytest.mark.asyncio
async def test_manual_message_sends_via_mock_platform(
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    token = await register_and_login(client, email="manual@example.com")
    result = await session.execute(select(User).where(User.email == "manual@example.com"))
    user = result.scalar_one()
    conversation = await create_conversation(session, user.id, platform="xiaohongshu")
    await create_agent_profile(
        session,
        user.id,
        auto_reply_enabled=False,
        active_platform="xiaohongshu",
    )
    await create_platform_connection(session, user.id, platform="xiaohongshu")

    response = await client.post(
        f"/api/v1/conversations/{conversation.id}/messages",
        headers={"Authorization": f"Bearer {token}"},
        json={"content": "Manual reply"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["content"] == "Manual reply"
    assert payload["status"] == "sent"
    assert payload["sender_type"] == "human"
