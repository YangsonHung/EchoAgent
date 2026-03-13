from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from forvix.db.models.message import Message
from forvix.db.models.user import User
from forvix.modules.llm.schemas import StreamChunk
from forvix.modules.tasks import jobs
from forvix.modules.tasks.runtime import AutomatedReplyRuntime
from tests.helpers.auth import register_and_login
from tests.helpers.factories import (
    create_agent_profile,
    create_conversation,
    create_message,
    create_platform_connection,
)


class FakeLLMGateway:
    async def resolve_model(self, model_key: str):
        raise NotImplementedError

    async def generate(self, request):
        raise NotImplementedError

    async def stream(self, request) -> AsyncIterator[StreamChunk]:
        async def iterate():
            yield StreamChunk(delta="Hello", provider="mock", model="mock")
            yield StreamChunk(delta=" world", provider="mock", model="mock")

        return iterate()


class FakeMarkdownLLMGateway:
    async def resolve_model(self, model_key: str):
        raise NotImplementedError

    async def generate(self, request):
        raise NotImplementedError

    async def stream(self, request) -> AsyncIterator[StreamChunk]:
        async def iterate():
            yield StreamChunk(
                delta="## 方案建议\n- **先试用** 7 天\n- 详情见 [链接](https://example.com)\n",
                provider="mock",
                model="mock",
            )

        return iterate()


class FakeRedis:
    def __init__(self) -> None:
        self.events: list[tuple[str, str]] = []

    async def publish(self, channel: str, payload: str) -> None:
        self.events.append((channel, payload))


@pytest.mark.asyncio
async def test_create_reply_job_for_message_creates_queued_job(
    client,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(jobs.generate_reply_for_job, "delay", lambda *_args, **_kwargs: None)
    await register_and_login(client, email="runtime@example.com")
    result = await session.execute(select(User).where(User.email == "runtime@example.com"))
    user = result.scalar_one()
    conversation = await create_conversation(session, user.id)
    await create_agent_profile(session, user.id, auto_reply_enabled=True)
    message = await create_message(session, conversation.id, content="Need a reply")

    runtime = AutomatedReplyRuntime(session)
    job = await runtime.create_reply_job_for_message(message.id)

    assert job is not None
    assert job.status == "queued"
    assert "Need a reply" in job.prompt_snapshot


@pytest.mark.asyncio
async def test_generate_reply_creates_assistant_message_and_events(
    client,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(jobs.generate_reply_for_job, "delay", lambda *_args, **_kwargs: None)
    await register_and_login(client, email="generate@example.com")
    result = await session.execute(select(User).where(User.email == "generate@example.com"))
    user = result.scalar_one()
    conversation = await create_conversation(session, user.id)
    await create_agent_profile(session, user.id, auto_reply_enabled=True)
    message = await create_message(session, conversation.id, content="Please help")

    runtime = AutomatedReplyRuntime(session)
    job = await runtime.create_reply_job_for_message(message.id)
    assert job is not None

    redis = FakeRedis()
    runtime = AutomatedReplyRuntime(session, redis=redis, llm_gateway=FakeLLMGateway())
    updated_job = await runtime.generate_reply(job.id)

    assert updated_job.status == "sending"
    assert updated_job.response_text == "Hello world"

    result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation.id, Message.role == "assistant")
        .order_by(Message.created_at.desc())
    )
    reply_message = result.scalar_one()
    assert reply_message.content == "Hello world"
    assert len(redis.events) >= 2


@pytest.mark.asyncio
async def test_send_reply_marks_job_and_message_sent(
    client,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(jobs.generate_reply_for_job, "delay", lambda *_args, **_kwargs: None)
    await register_and_login(client, email="send@example.com")
    result = await session.execute(select(User).where(User.email == "send@example.com"))
    user = result.scalar_one()
    conversation = await create_conversation(session, user.id, platform="xiaohongshu")
    await create_agent_profile(
        session,
        user.id,
        auto_reply_enabled=True,
        active_platform="xiaohongshu",
    )
    await create_platform_connection(session, user.id, platform="xiaohongshu")
    message = await create_message(session, conversation.id, content="Please help")

    runtime = AutomatedReplyRuntime(session)
    job = await runtime.create_reply_job_for_message(message.id)
    assert job is not None

    runtime = AutomatedReplyRuntime(session, llm_gateway=FakeLLMGateway())
    await runtime.generate_reply(job.id)
    sent_job = await runtime.send_reply(job.id)

    assert sent_job.status == "sent"

    result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation.id, Message.role == "assistant")
        .order_by(Message.created_at.desc())
    )
    reply_message = result.scalar_one()
    assert reply_message.status == "sent"
    assert reply_message.remote_message_id is not None


@pytest.mark.asyncio
async def test_generate_reply_normalizes_markdown_to_plain_text(
    client,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(jobs.generate_reply_for_job, "delay", lambda *_args, **_kwargs: None)
    await register_and_login(client, email="markdown@example.com")
    result = await session.execute(select(User).where(User.email == "markdown@example.com"))
    user = result.scalar_one()
    conversation = await create_conversation(session, user.id)
    await create_agent_profile(session, user.id, auto_reply_enabled=True)
    message = await create_message(session, conversation.id, content="给我一个建议")

    runtime = AutomatedReplyRuntime(session)
    job = await runtime.create_reply_job_for_message(message.id)
    assert job is not None

    runtime = AutomatedReplyRuntime(session, llm_gateway=FakeMarkdownLLMGateway())
    updated_job = await runtime.generate_reply(job.id)

    assert updated_job.response_text == "方案建议\n先试用 7 天\n详情见 链接"
