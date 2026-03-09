from __future__ import annotations

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.user import User
from forvix.modules.reply_engine.service import ReplyEngineService
from tests.helpers.auth import register_and_login
from tests.helpers.factories import create_agent_profile, create_conversation, create_message


@pytest.mark.asyncio
async def test_build_request_bundle_uses_profile_and_history(
    client,
    session: AsyncSession,
) -> None:
    await register_and_login(client, email="reply@example.com")
    result = await session.execute(select(User).where(User.email == "reply@example.com"))
    user = result.scalar_one()
    conversation = await create_conversation(session, user.id, platform="xiaohongshu")
    trigger_message = await create_message(
        session,
        conversation.id,
        content="Need help with pricing",
    )
    await create_agent_profile(
        session,
        user.id,
        persona_prompt="You are a premium sales assistant.",
        style_prompt="Short and persuasive.",
        active_platform="xiaohongshu",
        default_model_key="reply-primary",
    )

    service = ReplyEngineService(session)
    bundle = await service.build_request_bundle(user.id, conversation.id, trigger_message.id)

    assert bundle.context.model_key == "reply-primary"
    assert bundle.context.trigger_message_id == trigger_message.id
    assert bundle.request.messages[0].role == "system"
    assert "premium sales assistant" in bundle.context.system_prompt
    assert bundle.request.messages[-1].content == "Need help with pricing"
